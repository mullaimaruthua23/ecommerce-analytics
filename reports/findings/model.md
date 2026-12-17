# Can a checkout score identify late deliveries?

The outcome is actual delivery after the estimated calendar date, conditional on a recorded delivery and promise. Cancellations and missing labels are outside the estimand. The model assumes checkout prices, basket size, freight, state and promised date were known then. Olist does not supply version histories to verify that assumption. No delivery timestamps, reviews, post-order milestones, identifiers or customer history enter the inputs.

Training used 38,165 purchases before December 2017 with delivery recorded before February 2018. Validation used February–March 2018 purchases delivered before June. The two intervening months after each window allow labels to mature. The cutoff excludes 15 training and 11 validation rows with unresolved outcomes at those dates. Very long delays may be underrepresented. June–July 2018 is the final holdout. The partial last month is omitted.

Fit preprocessing only on training data. Non-dummy learners use balanced class weights. Pick the highest validation average precision (AP), then maximize validation F1 for its alert cutoff. The dummy predicts the same prior for all orders, so the F1 optimum flags everyone. PR AUC uses trapezoidal interpolation, which can be misleading for ties. AP is the primary ranking metric. Scores are uncalibrated.

| period     | model         |     n |   prevalence |   threshold |   precision |   recall |     f1 |   roc_auc |   pr_auc |     ap |   tn |    fp |   fn |   tp |
|:-----------|:--------------|------:|-------------:|------------:|------------:|---------:|-------:|----------:|---------:|-------:|-----:|------:|-----:|-----:|
| Validation | Dummy prior   | 13547 |       0.1656 |      0.0532 |      0.1656 |   1.0000 | 0.2841 |    0.5000 |   0.5828 | 0.1656 |    0 | 11304 |    0 | 2243 |
| Validation | Logistic      | 13547 |       0.1656 |      0.4207 |      0.3309 |   0.4498 | 0.3813 |    0.6618 |   0.2773 | 0.2777 | 9264 |  2040 | 1234 | 1009 |
| Validation | Random forest | 13547 |       0.1656 |      0.4323 |      0.2782 |   0.4944 | 0.3561 |    0.6384 |   0.2607 | 0.2611 | 8427 |  2877 | 1134 | 1109 |
| Validation | Boosting      | 13547 |       0.1656 |      0.4353 |      0.2339 |   0.5435 | 0.3271 |    0.6259 |   0.2553 | 0.2557 | 7312 |  3992 | 1024 | 1219 |
| Test       | Logistic      | 12252 |       0.0228 |      0.4207 |      0.0362 |   0.8029 | 0.0692 |    0.7265 |   0.0599 | 0.0610 | 6006 |  5967 |   55 |  224 |

**Logistic** flagged 6,191 orders, including 224 actual delays, and missed 55. Compare test precision with the test prevalence, not the validation prevalence. The observed shift in delay frequency makes this cutoff unsuitable for automatic outreach without a more recent validation window and a cost or capacity constraint.

## Validation permutation importance

Mean decline in AP over five shuffles, holding other columns fixed. Correlated inputs may split importance and effects are not causal.

| feature        |   AP loss |      SD |
|:---------------|----------:|--------:|
| customer_state |   0.11004 | 0.00165 |
| promise_days   |   0.03023 | 0.00168 |
| freight        |   0.00908 | 0.00087 |
| n_items        |   0.00459 | 0.00063 |
| month          |   0.00353 | 0.00067 |
| hour           |   0.00124 | 0.00027 |
| weekday        |   0.00021 | 0.00025 |
| revenue        |  -0.00022 | 0.00009 |

Run `python -m src.olist_analytics.prediction` to fit and save the preprocessing pipeline, feature list and threshold in `data/processed/late_delivery.joblib`. Load only locally generated artifacts with the pinned scikit-learn version. For new prepared checkout rows use `features(rows)`, then compare the positive-class score from `pipeline.predict_proba` with the saved threshold.
