"""Build order, line-item and customer tables from the public Olist extracts."""

import pandas as pd

from load_raw import OUT, get_engine, read_sources, save_tables
from src.olist_analytics.quality import Tables, cents


def customer_segments(orders: pd.DataFrame) -> pd.DataFrame:
    """Midrank quintiles with tied frequency counts capped at five."""
    orders = orders.assign(revenue=cents(orders.revenue))
    snapshot = orders.order_purchase_timestamp.max().normalize() + pd.Timedelta(days=1)
    rfm = (
        orders.groupby("customer_unique_id")
        .agg(
            last=("order_purchase_timestamp", "max"),
            frequency=("order_id", "size"),
            monetary=("revenue", "sum"),
        )
        .reset_index()
    )
    rfm["recency"] = (snapshot - rfm.pop("last").dt.normalize()).dt.days
    rfm["monetary"] = rfm.monetary / 100
    for column, score in [("recency", "r_score"), ("monetary", "m_score")]:
        rank = rfm[column].rank(ascending=column != "recency", pct=True)
        rfm[score] = pd.cut(rank, [0, 0.2, 0.4, 0.6, 0.8, 1], labels=False) + 1
    rfm["f_score"] = rfm.frequency.clip(upper=5)
    recent, stale = rfm.r_score >= 4, rfm.r_score <= 2
    repeat, valuable = rfm.f_score >= 2, rfm.m_score >= 4
    rfm["segment"] = "Needs Attention"
    rfm.loc[stale, "segment"] = "Inactive"
    rfm.loc[stale & valuable, "segment"] = "At Risk (High Value)"
    rfm.loc[recent & ~repeat, "segment"] = "New / Recent"
    rfm.loc[repeat & ~stale, "segment"] = "Loyal"
    rfm.loc[repeat & recent & valuable, "segment"] = "Champions"
    return rfm


def build(data: Tables) -> Tables:
    """Aggregate each child relation before constructing the order fact."""
    orders = data["orders"].copy()
    if orders.order_id.isna().any() or orders.order_id.duplicated().any():
        raise ValueError("Conflicting order IDs")
    for col in [
        "order_purchase_timestamp",
        "order_delivered_customer_date",
        "order_estimated_delivery_date",
    ]:
        orders[col] = pd.to_datetime(orders[col])
    orders = orders.loc[
        (orders.order_status == "delivered") & orders.order_delivered_customer_date.notna()
    ].copy()
    if orders.order_purchase_timestamp.isna().any():
        raise ValueError("Missing purchase timestamp")
    orders["order_month"] = orders.order_purchase_timestamp.dt.strftime("%Y-%m")
    actual = orders.order_delivered_customer_date.dt.normalize()
    orders["delivery_days"] = (actual - orders.order_purchase_timestamp.dt.normalize()).dt.days
    delay = (actual - orders.order_estimated_delivery_date.dt.normalize()).dt.days
    orders["delay_days"] = delay
    orders["is_late"] = (delay > 0).where(delay.notna()).astype("Int64")

    items = data["order_items"]
    if items.duplicated(["order_id", "order_item_id"]).any():
        raise ValueError("Duplicate order line")
    if items.price.isna().any():
        raise ValueError("Missing item price")
    totals = (
        items.assign(price=cents(items.price), freight_value=cents(items.freight_value))
        .groupby("order_id")
        .agg(
            revenue=("price", "sum"),
            freight=("freight_value", "sum"),
            n_items=("order_item_id", "size"),
        )
    )
    totals[["revenue", "freight"]] = totals[["revenue", "freight"]] / 100
    payments = (
        data["order_payments"]
        .assign(payment_value=cents(data["order_payments"].payment_value))
        .groupby("order_id")
        .agg(
            payment_value=("payment_value", "sum"),
            payment_type=("payment_type", "first"),
            methods=("payment_type", "nunique"),
        )
    )
    payments["payment_value"] /= 100
    payments.loc[payments.pop("methods") > 1, "payment_type"] = "mixed"
    reviews = data["order_reviews"].groupby("order_id").review_score.mean()
    customers = data["customers"][
        ["customer_id", "customer_unique_id", "customer_city", "customer_state"]
    ]
    fact = orders.merge(customers, how="left", on="customer_id", validate="many_to_one")
    fact = (
        fact.join(totals, on="order_id", how="inner")
        .join(payments, on="order_id")
        .join(reviews, on="order_id")
    )
    fact = fact[
        [
            "order_id",
            "customer_unique_id",
            "customer_city",
            "customer_state",
            "order_purchase_timestamp",
            "order_month",
            "delivery_days",
            "delay_days",
            "is_late",
            "revenue",
            "freight",
            "n_items",
            "payment_value",
            "payment_type",
            "review_score",
        ]
    ].copy()
    if fact.empty or fact.customer_unique_id.isna().any():
        raise ValueError("Expected delivered orders with identified customers")
    fact["revenue"] = fact.revenue.round(2)
    products = data["products"].merge(
        data["product_category_name_translation"],
        on="product_category_name",
        how="left",
        validate="many_to_one",
    )
    lines = items.merge(
        fact[["order_id", "order_month", "customer_state"]],
        on="order_id",
        validate="many_to_one",
    )
    lines = lines.merge(
        products[["product_id", "product_category_name_english"]],
        on="product_id",
        how="left",
        validate="many_to_one",
    )
    lines["category"] = lines.pop("product_category_name_english").fillna("unknown")
    rfm = customer_segments(fact)
    amounts = [cents(s).sum() for s in (fact.revenue, lines.price, rfm.monetary)]
    if (
        len(set(amounts)) != 1
        or len(lines) != fact.n_items.sum()
        or rfm.frequency.sum() != len(fact)
    ):
        raise ValueError("Order, item and customer totals do not reconcile")
    return {"fact_orders": fact, "fact_items": lines, "rfm": rfm}


def publish(engine, tables: Tables, out=OUT) -> None:
    for name, frame in tables.items():
        frame.to_csv(out / f"{name}.csv", index=False)
    save_tables(engine, tables)


if __name__ == "__main__":
    publish(get_engine(), build(read_sources()))
