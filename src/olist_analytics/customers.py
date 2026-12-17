"""Observed customer value and delivered-order cohorts, measured by purchase month."""

import pandas as pd

from .quality import Tables, cents

ID = "customer_unique_id"


def cohorts(f: pd.DataFrame) -> Tables:
    """Dense observed months, including genuine zeros. Suppress partial final-month rates."""
    a = f.sort_values([ID, "order_purchase_timestamp", "order_id"]).copy()
    a["purchase"] = a.order_purchase_timestamp.dt.normalize()
    a["sales_cents"] = cents(a.revenue)
    a["gap"] = a.groupby(ID).purchase.diff().dt.days
    c = (
        a.groupby(ID)
        .agg(
            first_date=("purchase", "min"),
            frequency=("order_id", "size"),
            historical_cents=("sales_cents", "sum"),
            return_days=("gap", "first"),
        )
        .reset_index()
    )
    c["cohort"] = c.first_date.dt.strftime("%Y-%m")
    end = a.purchase.max().to_period("M").start_time
    c["repeat_90d"] = (
        c.return_days.le(90).where(c.first_date + pd.Timedelta(days=90) < end).astype("Int64")
    )
    c["historical_revenue"] = c.pop("historical_cents") / 100
    a = a.merge(c[[ID, "cohort"]], on=ID, validate="m:1")
    active = (
        a.groupby(["cohort", "order_month"])
        .agg(active=(ID, "nunique"), sales=("sales_cents", "sum"))
        .reset_index()
    )
    months = pd.DataFrame(
        {"order_month": pd.period_range(a.purchase.min(), end, freq="M").astype(str)}
    )
    grid = (
        c.groupby("cohort")
        .size()
        .rename("size")
        .reset_index()
        .merge(months, how="cross")
        .query("order_month>=cohort")
    )
    grid = grid.merge(active, how="left", on=["cohort", "order_month"]).fillna(0)
    grid["active"] = grid.active.astype(int)
    grid["age"] = (
        pd.PeriodIndex(grid.order_month, freq="M").asi8 - pd.PeriodIndex(grid.cohort, freq="M").asi8
    )
    grid["retention"] = (grid.active / grid["size"]).where(grid.order_month < end.strftime("%Y-%m"))
    grid["revenue"] = grid.pop("sales") / 100
    return {"customer_value": c, "cohorts": grid, "calendar_months": months}
