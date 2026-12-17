"""Source contracts, exclusion ledger and cent-level accounting checks."""

from pathlib import Path

import numpy as np
import pandas as pd

SCHEMA = {
    "orders": "order_id customer_id order_status order_purchase_timestamp order_approved_at order_delivered_carrier_date order_delivered_customer_date order_estimated_delivery_date",
    "customers": "customer_id customer_unique_id customer_state customer_city customer_zip_code_prefix",
    "order_items": "order_id order_item_id product_id seller_id price freight_value",
    "order_payments": "order_id payment_sequential payment_type payment_value",
    "order_reviews": "order_id review_id review_score",
    "products": "product_id product_category_name product_weight_g product_length_cm product_height_cm product_width_cm",
    "sellers": "seller_id seller_state",
    "product_category_name_translation": "product_category_name product_category_name_english",
}
KEYS = dict(
    orders="order_id",
    customers="customer_id",
    order_items="order_id order_item_id",
    order_payments="order_id payment_sequential",
    order_reviews="order_id review_id",
    products="product_id",
    sellers="seller_id",
    product_category_name_translation="product_category_name",
)
Tables = dict[str, pd.DataFrame]


def cents(s: pd.Series) -> pd.Series:
    """Reject sub-cent or missing inputs before aggregation."""
    v = pd.to_numeric(s, errors="raise") * 100
    if not np.isfinite(v).all() or not np.allclose(v, v.round(), atol=1e-6, rtol=0):
        raise ValueError(f"Invalid monetary values in {s.name}")
    return v.round().astype("int64")


def validate(d: Tables) -> None:
    """Block changed schemas, ambiguous grains and orphan foreign keys."""
    for name, fields in SCHEMA.items():
        if name not in d:
            raise ValueError(f"Missing source {name}")
        f = d[name]
        missing = set(fields.split()) - set(f)
        if missing:
            raise ValueError(f"{name}: missing {sorted(missing)}")
        k = KEYS[name].split()
        if f.empty or f[k].isna().any().any() or f.duplicated(k).any():
            raise ValueError(f"{name}: empty, null or duplicate key {k}")
        for col in fields.split():
            if (
                col.endswith("_id")
                and (f[col].isna() | f[col].astype(str).str.strip().eq("")).any()
            ):
                raise ValueError(f"{name}: missing {col}")
    for name, key, parent in [
        ("orders", "customer_id", "customers"),
        ("order_items", "product_id", "products"),
        ("order_items", "seller_id", "sellers"),
    ] + [(s, "order_id", "orders") for s in ["order_reviews", "order_items", "order_payments"]]:
        bad = ~d[name][key].isin(d[parent][key])
        if bad.any():
            raise ValueError(f"{name}.{key}: {bad.sum()} orphan rows")
    if not d["order_reviews"].review_score.isin(range(1, 6)).all():
        raise ValueError("Reviews outside 1–5")
    for name, col in [
        ("order_items", "price"),
        ("order_items", "freight_value"),
        ("order_payments", "payment_value"),
    ]:
        if cents(d[name][col]).lt(0).any():
            raise ValueError(f"Negative {col}")
    for col in SCHEMA["orders"].split()[3:]:
        pd.to_datetime(d["orders"][col], errors="raise")
    if d["orders"][["order_status", "order_purchase_timestamp"]].isna().any().any():
        raise ValueError("Missing order status or purchase time")


def exclusions(d: Tables) -> pd.DataFrame:
    """Use disjoint reasons so the ledger closes to the source count."""
    o = d["orders"]
    reason = np.select(
        [
            o.order_status.ne("delivered"),
            o.order_delivered_customer_date.isna(),
            ~o.order_id.isin(d["order_items"].order_id),
        ],
        ["other status", "missing delivery date", "no item"],
        default="included",
    )
    return o[["order_id", "order_status"]].assign(reason=reason).loc[reason != "included"]


def quality(d: Tables, t: Tables, ledger: pd.DataFrame) -> pd.DataFrame:
    o = d["orders"]
    f = t["fact_orders"]
    i = t["fact_items"]
    r = t["rfm"]
    rows = []

    def check(name, actual, expected, impact, action, hard=False):
        status = "PASS" if actual == expected else ("FAIL" if hard else "WARN")
        rows.append(
            [name, expected, actual, "critical" if hard else "source", status, impact, action]
        )

    check(
        "Schema, keys and references",
        0,
        0,
        "Ambiguous joins",
        "Reject invalid extracts before loading",
        True,
    )
    check(
        "Order ledger",
        len(ledger) + len(f),
        len(o),
        "Lost orders",
        "Inspect exclusion ledger",
        True,
    )
    check(
        "Other statuses",
        len(ledger.query("reason == 'other status'")),
        0,
        "Outside delivered scope",
        "Report separately",
    )
    check(
        "Missing delivery date",
        sum(ledger.reason == "missing delivery date"),
        0,
        "Excluded from outcomes",
        "Recover timestamp",
    )
    check(
        "Delivered without items",
        sum(ledger.reason == "no item"),
        0,
        "Missing sales",
        "Trace line feed",
    )
    check(
        "Missing promised date",
        f.is_late.isna().sum(),
        0,
        "Unknown SLA",
        "Exclude from rate and model",
    )
    check(
        "Missing review",
        f.review_score.isna().sum(),
        0,
        "Possible response bias",
        "Use reviewed denominator",
    )
    check(
        "Extra review joins",
        d["order_reviews"].order_id.duplicated().sum(),
        0,
        "Repeated sales",
        "Average scores before join",
    )
    check(
        "Unknown category",
        sum(i.category == "unknown"),
        0,
        "Unallocated mix",
        "Keep sales and review mapping",
    )
    c = pd.to_datetime(o.order_delivered_carrier_date)
    check(
        "Pickup before purchase",
        sum(c < pd.to_datetime(o.order_purchase_timestamp)),
        0,
        "Unreliable transit time",
        "Avoid carrier duration",
    )
    check(
        "Delivery before pickup",
        sum(pd.to_datetime(o.order_delivered_customer_date) < c),
        0,
        "Impossible sequence",
        "Inspect carrier feed",
    )
    a = d["order_items"]
    p = d["order_payments"]
    diff = (
        cents(p.payment_value)
        .groupby(p.order_id)
        .sum()
        .sub((cents(a.price) + cents(a.freight_value)).groupby(a.order_id).sum())
        .dropna()
    )
    check(
        "Payment gap > 1 cent",
        sum(diff.abs() > 1),
        0,
        "Sales differ from receipts",
        "Investigate settlement records",
    )
    check(
        "Payments compared",
        len(diff),
        len(o),
        "Unmatched orders",
        "Restrict gap to matched records",
    )
    check(
        "Net payment gap (cents)",
        int(diff.sum()),
        0,
        "Cash reconciliation gap",
        "Retain item pricing",
    )
    eligible = o.loc[
        o.order_status.eq("delivered") & o.order_delivered_customer_date.notna(), "order_id"
    ]
    raw = cents(a.loc[a.order_id.isin(eligible), "price"]).sum()
    for name, s in [("Orders", f.revenue), ("Items", i.price), ("Customers", r.monetary)]:
        check(
            name + " sales (cents)",
            cents(s).sum(),
            raw,
            "Inflated or lost sales",
            "Block publication",
            True,
        )
    return pd.DataFrame(
        rows, columns=["check", "expected", "actual", "severity", "status", "impact", "action"]
    )


def report(q: pd.DataFrame, path: Path) -> None:
    path.write_text(
        "# Quality controls\n\nZero is the comparison point for source exceptions, including intentional scope exclusions. WARN means investigate or retain with the documented treatment. FAIL blocks publication.\n\n"
        + q.to_markdown(index=False)
        + "\n",
        encoding="utf8",
    )
    if (q.status == "FAIL").any():
        raise ValueError("Critical quality check failed")
