"""Produce a self-contained, accessible SVG from order-level metrics."""

from html import escape
from pathlib import Path

import pandas as pd


def dashboard(orders: pd.DataFrame, path: Path) -> None:
    monthly = orders.groupby("order_month").revenue.sum().sort_index()
    scores = orders.groupby("is_late").review_score.mean()
    states = orders.groupby("customer_state").is_late.sum().nlargest(5)
    ink, muted, teal, orange = "#112f43", "#496577", "#087c73", "#cb5429"
    svg = [
        (
            '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1000 570" '
            'font-family="DejaVu Sans, sans-serif" role="img">'
        ),
        "<title>Olist sales, delivery performance and customer ratings</title>",
    ]

    def box(x, y, width, height, color):
        svg.append(
            f'<rect x="{x}" y="{y}" width="{width:.2f}" height="{height:.2f}" fill="{color}"/>'
        )

    def label(x, y, value, size=15, color=ink, bold=400, anchor="start"):
        svg.append(
            f'<text x="{x}" y="{y}" fill="{color}" font-size="{size}" '
            f'font-weight="{bold}" text-anchor="{anchor}">{escape(str(value))}</text>'
        )

    box(0, 0, 1000, 570, "#f3f7f8")
    box(0, 0, 1000, 142, ink)
    label(32, 36, "OLIST    /    BRAZIL   +   DELIVERED ORDERS", 15, "#75e0cd", 700)
    label(
        965,
        36,
        f"{monthly.index[0]}   –   {monthly.index[-1]}",
        15,
        "white",
        400,
        "end",
    )
    metrics = [
        ("Item sales", f"R$ {orders.revenue.sum():,.2f}"),
        ("Orders", f"{len(orders):,}"),
        ("Average order", f"R$ {orders.revenue.mean():,.2f}"),
        (
            "Late deliveries",
            f"{orders.is_late.mean():.2%}" if orders.is_late.count() else "N/A",
        ),
    ]
    for x, (title, value) in zip([32, 355, 553, 800], metrics):
        label(x, 75, title, 16, "#c5d8df")
        label(x, 114, value, 28, "white", 700)
    label(32, 183, "Monthly item sales", 21, ink, 700)
    label(
        965,
        183,
        f"Peak   /   {monthly.idxmax()}   ·   R$ {monthly.max():,.0f}",
        16,
        teal,
        700,
        "end",
    )
    span = monthly.reindex(
        pd.period_range(monthly.index[0], monthly.index[-1], freq="M").astype(str)
    )
    step = 936 / len(span)
    for i, (month, sales) in enumerate(span.fillna(0).items()):
        h = 123 * sales / max(monthly.max(), 1)
        x = 32 + i * step
        box(x, 330 - h, step * 0.79, h, teal if sales == monthly.max() else "#72bdb4")
        if i % max(1, (len(span) + 7) // 8) == 0:
            label(x, 353, month, 13, muted)
    box(32, 375, 936, 1, "#cadbe0")
    label(32, 413, "Average review score", 19, ink, 700)
    for i, name in enumerate(["On time", "Late"]):
        y = 448 + i * 49
        label(32, y, name)
        score = scores.get(i)
        if pd.notna(score):
            box(116, y - 14, 245, 17, "#dce7ea")
            box(116, y - 14, 49 * score, 17, [teal, orange][i])
            label(372, y, f"{score:.2f} / 5", 15, ink, 700)
    label(519, 413, "Late orders by state", 19, ink, 700)
    for i, (state, count) in enumerate(states.items()):
        x = 519 + i * 91
        label(x, 447, state, 15, muted)
        label(x, 478, f"{count:,}", 21, ink, 700)
        box(x, 494, 70 * count / max(states.max(), 1), 6, orange)
    label(
        32,
        547,
        "Source: Olist   /   Purchase month   ·   Freight excluded   ·   Ratings averaged by order",
        14,
        muted,
    )
    path.write_text("\n".join(svg + ["</svg>", ""]), encoding="utf-8")
