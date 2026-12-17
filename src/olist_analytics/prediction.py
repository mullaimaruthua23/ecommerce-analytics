"""Purchase-time late delivery experiment. Run with python -m src.olist_analytics.prediction."""

from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.inspection import permutation_importance
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    auc,
    average_precision_score,
    confusion_matrix,
    f1_score,
    precision_recall_curve,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from threadpoolctl import threadpool_limits

from build_master import build
from load_raw import OUT, read_sources

from .quality import Tables

FEATURES = [
    "customer_state",
    "revenue",
    "freight",
    "n_items",
    "promise_days",
    "weekday",
    "hour",
    "month",
]
SEED = 41


def features(f: pd.DataFrame) -> pd.DataFrame:
    """Explicit allow-list. Require basket, destination and delivery promise at checkout."""
    t = f.order_purchase_timestamp
    return f.assign(
        promise_days=(f.order_estimated_delivery_date.dt.normalize() - t.dt.normalize()).dt.days,
        weekday=t.dt.dayofweek,
        hour=t.dt.hour,
        month=t.dt.month,
    )[FEATURES].copy()


def prepare(data: Tables) -> pd.DataFrame:
    f = build(data)["fact_orders"]
    raw = data["orders"][
        ["order_id", "order_estimated_delivery_date", "order_delivered_customer_date"]
    ].copy()
    for col in raw.columns[1:]:
        raw[col] = pd.to_datetime(raw[col])
    return (
        f.merge(raw, on="order_id", validate="1:1")
        .dropna(subset=["is_late"])
        .sort_values(["order_purchase_timestamp", "order_id"])
    )


def windows(f: pd.DataFrame) -> tuple:
    """Hold back two months for training and validation outcomes to become known."""
    t = f.order_purchase_timestamp
    actual = f.order_delivered_customer_date
    return (
        (t < "2017-12-01") & (actual < "2018-02-01"),
        (t >= "2018-02-01") & (t < "2018-04-01") & (actual < "2018-06-01"),
        (t >= "2018-06-01") & (t < "2018-08-01"),
    )


def evaluate(y: pd.Series, p: np.ndarray, threshold: float) -> dict:
    pred = p >= threshold
    precision, recall, _ = precision_recall_curve(y, p)
    tn, fp, fn, tp = confusion_matrix(y, pred, labels=[0, 1]).ravel()
    return dict(
        n=len(y),
        prevalence=y.mean(),
        threshold=threshold,
        precision=precision_score(y, pred, zero_division=0),
        recall=recall_score(y, pred),
        f1=f1_score(y, pred),
        roc_auc=roc_auc_score(y, p),
        pr_auc=auc(recall, precision),
        ap=average_precision_score(y, p),
        tn=tn,
        fp=fp,
        fn=fn,
        tp=tp,
    )


def run(out: Path = OUT) -> None:
    f = prepare(read_sources())
    x = features(f)
    y = f.is_late.astype(int)
    tr, va, te = windows(f)
    models = {
        "Dummy prior": DummyClassifier(strategy="prior"),
        "Logistic": LogisticRegression(class_weight="balanced", max_iter=1000, random_state=SEED),
        "Random forest": RandomForestClassifier(
            n_estimators=100,
            max_depth=10,
            min_samples_leaf=25,
            class_weight="balanced",
            random_state=SEED,
            n_jobs=2,
        ),
        "Boosting": HistGradientBoostingClassifier(
            class_weight="balanced",
            max_iter=120,
            max_leaf_nodes=15,
            min_samples_leaf=40,
            early_stopping=False,
            random_state=SEED,
        ),
    }
    rows = []
    best = -1
    for name, model in models.items():
        prep = ColumnTransformer(
            [
                (
                    "state",
                    OneHotEncoder(handle_unknown="ignore", sparse_output=False),
                    ["customer_state"],
                ),
                ("numeric", StandardScaler(), FEATURES[1:]),
            ]
        )
        pipeline = make_pipeline(prep, model).fit(x[tr], y[tr])
        p = pipeline.predict_proba(x[va])[:, 1]
        precision, recall, thresholds = precision_recall_curve(y[va], p)
        scores = 2 * precision * recall / np.maximum(precision + recall, 1e-12)
        threshold = float(thresholds[scores[:-1].argmax()])
        metrics = evaluate(y[va], p, threshold)
        rows.append(dict(period="Validation", model=name, **metrics))
        if metrics["ap"] > best:
            best = metrics["ap"]
            selected = (name, pipeline, threshold)
    name, pipeline, threshold = selected
    out.mkdir(exist_ok=True, parents=True)
    joblib.dump(
        dict(pipeline=pipeline, threshold=threshold, features=FEATURES),
        out / "late_delivery.joblib",
        compress=3,
    )
    importance = permutation_importance(
        pipeline, x[va], y[va], scoring="average_precision", random_state=SEED, n_repeats=5
    )
    ranking = pd.DataFrame(
        {
            "feature": FEATURES,
            "AP loss": importance.importances_mean,
            "SD": importance.importances_std,
        }
    ).sort_values("AP loss", ascending=False)
    # Evaluate the frozen winner once. No test-based retuning.
    result = evaluate(y[te], pipeline.predict_proba(x[te])[:, 1], threshold)
    rows.append(dict(period="Test", model=name, **result))
    metrics = pd.DataFrame(rows)
    metrics.to_csv(out / "model_metrics.csv", index=False)
    ranking.to_csv(out / "importance.csv", index=False)
    doc = f"""# Can a checkout score identify late deliveries?

The outcome is actual delivery after the estimated calendar date, conditional on a recorded delivery and promise. Cancellations and missing labels are outside the estimand. The model assumes checkout prices, basket size, freight, state and promised date were known then. Olist does not supply version histories to verify that assumption. No delivery timestamps, reviews, post-order milestones, identifiers or customer history enter the inputs.

Training used {tr.sum():,} purchases before December 2017 with delivery recorded before February 2018. Validation used February–March 2018 purchases delivered before June. The two intervening months after each window allow labels to mature. The cutoff excludes {sum((f.order_purchase_timestamp < "2017-12-01") & ~tr)} training and {sum(f.order_purchase_timestamp.between("2018-02-01", "2018-04-01", inclusive="left") & ~va)} validation rows with unresolved outcomes at those dates. Very long delays may be underrepresented. June–July 2018 is the final holdout. The partial last month is omitted.

Fit preprocessing only on training data. Non-dummy learners use balanced class weights. Pick the highest validation average precision (AP), then maximize validation F1 for its alert cutoff. The dummy predicts the same prior for all orders, so the F1 optimum flags everyone. PR AUC uses trapezoidal interpolation, which can be misleading for ties. AP is the primary ranking metric. Scores are uncalibrated.

{metrics.to_markdown(index=False, floatfmt=".4f")}

**{name}** flagged {result["fp"] + result["tp"]:,} orders, including {result["tp"]:,} actual delays, and missed {result["fn"]:,}. Compare test precision with the test prevalence, not the validation prevalence. The observed shift in delay frequency makes this cutoff unsuitable for automatic outreach without a more recent validation window and a cost or capacity constraint.

## Validation permutation importance

Mean decline in AP over five shuffles, holding other columns fixed. Correlated inputs may split importance and effects are not causal.

{ranking.to_markdown(index=False, floatfmt=".5f")}

Run `python -m src.olist_analytics.prediction` to fit and save the preprocessing pipeline, feature list and threshold in `data/processed/late_delivery.joblib`. Load only locally generated artifacts with the pinned scikit-learn version. For new prepared checkout rows use `features(rows)`, then compare the positive-class score from `pipeline.predict_proba` with the saved threshold.
"""
    (out / "model.md").write_text(doc, encoding="utf8")
    print(metrics.to_string(index=False))


if __name__ == "__main__":
    with threadpool_limits(limits=2):
        run()
