"""Materialize typed, low-width CSV inputs for the Power BI import model."""

from pathlib import Path

import pandas as pd

from .quality import Tables


def export_bi(t: Tables, out: Path) -> None:
    f = t["fact_orders"].copy()
    f["purchase_date"] = f.order_purchase_timestamp.dt.normalize()
    f["timing"] = f.is_late.map({1: "Late", 0: "On time"}).fillna("Unknown")
    f["delay_band"] = (
        pd.cut(
            f.delay_days,
            [-float("inf"), 0, 3, 7, float("inf")],
            labels=["0 On time", "1–3 days", "4–7 days", "8+ days"],
        )
        .astype("string")
        .fillna("Unknown")
    )
    c = t["customer_value"].merge(
        t["rfm"][["customer_unique_id", "segment", "r_score", "f_score", "m_score"]],
        on="customer_unique_id",
        validate="1:1",
    )
    f = f.merge(c[["customer_unique_id", "cohort"]], on="customer_unique_id", validate="m:1")
    f["age"] = (
        pd.PeriodIndex(f.order_month, freq="M").asi8 - pd.PeriodIndex(f.cohort, freq="M").asi8
    )
    i = t["fact_items"].merge(
        f[["order_id", "customer_unique_id", "purchase_date"]], on="order_id", validate="m:1"
    )
    dates = pd.date_range(
        f"{f.purchase_date.min().year}-01-01", f"{f.purchase_date.max().year}-12-31"
    )
    dims = {
        "DimDate": pd.DataFrame(
            {"Date": dates, "Year": dates.year, "Month": dates.strftime("%Y-%m")}
        ),
        "DimCustomer": c,
        "DimSeller": t["raw_sellers"][["seller_id", "seller_state"]],
        "DimProduct": i[["product_id", "category"]].drop_duplicates(),
        "Age": pd.DataFrame({"Months": range(t["cohorts"].age.max() + 1)}),
        "FactOrders": f[
            [
                "order_id",
                "customer_unique_id",
                "purchase_date",
                "customer_state",
                "customer_city",
                "delivery_days",
                "is_late",
                "review_score",
                "freight",
                "revenue",
                "delay_band",
                "timing",
                "age",
            ]
        ],
        "FactOrderItems": i[
            [
                "order_id",
                "order_item_id",
                "customer_unique_id",
                "purchase_date",
                "product_id",
                "seller_id",
                "price",
            ]
        ],
    }
    for name, frame in dims.items():
        frame.to_csv(out / (name + ".csv"), index=False, date_format="%Y-%m-%d")
