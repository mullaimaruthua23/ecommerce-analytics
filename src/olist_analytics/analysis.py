"""Produce reproducible case-study graphics and numerical exhibits from the published build."""

import shutil
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from matplotlib.ticker import PercentFormatter
from scipy.stats import mannwhitneyu

from load_raw import OUT

FIG = Path("reports/figures")
DOC = Path("reports/findings")
INK, TEAL, RUST, PALE = "#15314C", "#05796F", "#BA492A", "#B0DAD5"


def read(name: str) -> pd.DataFrame:
    return pd.read_csv(OUT / (name + ".csv"))


def reviews(f: pd.DataFrame) -> str:
    """Mann–Whitney with half credit for ties. Compare first orders as a sensitivity check."""

    def compare(x):
        late = x.loc[x.is_late == 1, "review_score"].dropna()
        on = x.loc[x.is_late == 0, "review_score"].dropna()
        stat = mannwhitneyu(on, late, alternative="two-sided", method="asymptotic")
        p = "< 0.001" if stat.pvalue < 0.001 else f"= {stat.pvalue:.4f}"
        return f"On time n={len(on):,}, median {on.median():g}. Late n={len(late):,}, median {late.median():g}. U={stat.statistic:,.1f}, two-sided p {p}. Probability of superiority {stat.statistic / (len(on) * len(late)):.2%}."

    first = f.sort_values(["order_purchase_timestamp", "order_id"]).drop_duplicates(
        "customer_unique_id"
    )
    return f"""## Do the rating distributions differ?

{compare(f)}

**First purchase per buyer only.** {compare(first)}

A random reviewed on-time order outranks a random reviewed late order with the probability above, giving ties half credit. We use a tie-corrected asymptotic Mann–Whitney test on order means. Multiple reviews can create fractional scores. Repeated buyers violate strict independence in the full comparison, hence the first-order sensitivity analysis. The test compares distributions, not just medians. Review nonresponse, product mix, geography, time and promised lead time can confound the association. No causal attribution follows.
"""


def chart(title: str, caption: str, large: bool = False):
    fig, ax = plt.subplots(figsize=(11, 7.8 if large else 5.7))
    fig.subplots_adjust(left=0.21, right=0.95, bottom=0.21, top=0.81)
    fig.text(
        0.045,
        0.933,
        "OLIST     /     BRAZIL                                      DELIVERED PURCHASES",
        fontsize=10,
        color=TEAL,
        weight="bold",
    )
    fig.text(0.045, 0.86, title, fontsize=17, weight="bold", color=INK)
    fig.text(0.045, 0.091, caption, fontsize=10, color=INK)
    fig.text(
        0.045,
        0.035,
        "Source: Olist Brazilian E-Commerce Public Dataset   •   September 2016 – August 2018",
        fontsize=9,
        color="#557082",
    )
    ax.grid(axis="y", color="#E2EBF0")
    ax.set_axisbelow(True)
    return ax


def save(ax, name: str) -> None:
    ax.figure.savefig(FIG / (name + ".svg"), metadata={"Date": None})
    plt.close(ax.figure)


def bars(s, name, title, caption, fmt):
    ax = chart(title, caption)
    s = s.sort_values()
    ax.grid(False)
    b = ax.barh(s.index, s, color=[PALE] * (len(s) - 1) + [TEAL], height=0.72)
    ax.bar_label(b, labels=[fmt.format(x) for x in s], padding=5, fontsize=10, color=INK)
    ax.set_xlim(0, s.max() * 1.25)
    ax.set_xticks([])
    save(ax, name)


def main() -> None:
    FIG.mkdir(exist_ok=True, parents=True)
    DOC.mkdir(exist_ok=True, parents=True)
    sns.set_theme(style="white", font_scale=0.94)
    plt.rcParams.update(
        {
            "svg.fonttype": "none",
            "svg.hashsalt": "olist",
            "axes.spines.top": False,
            "axes.spines.right": False,
            "axes.spines.left": False,
            "axes.spines.bottom": False,
            "text.color": INK,
        }
    )
    f, i, r, c, g = map(read, ["fact_orders", "fact_items", "rfm", "customer_value", "cohorts"])
    m = read("Q37").query("order_month >= '2017-01'")
    ax = chart(
        "Monthly merchandise sales · R$ thousands",
        "The chart begins in January 2017 to avoid sparse launch months. August 2018 is incomplete.",
    )
    ax.bar(
        range(len(m)),
        m.revenue / 1000,
        color=[TEAL if v == m.revenue.max() else PALE for v in m.revenue],
    )
    ax.set_xticks(range(0, len(m), 3), m.order_month.iloc[::3])
    save(ax, "monthly")
    cats = i.groupby("category").price.sum().nlargest(8)
    cats.index = cats.index.str.replace("_", " ").str.title()
    bars(
        cats,
        "categories",
        "Leading categories · item sales",
        f"The first three categories represent {cats.iloc[:3].sum() / f.revenue.sum():.1%} of sales. Freight is excluded.",
        "R$ {:,.0f}",
    )
    products = i.groupby("product_id").price.sum().nlargest(8)
    products.index = products.index.str[:10]
    bars(
        products,
        "products",
        "Leading products · item sales",
        "Labels show the first ten characters of each product ID. Rank by value can differ from unit volume.",
        "R$ {:,.0f}",
    )
    bars(
        r.segment.value_counts(),
        "rfm",
        "Buyers by RFM segment",
        "High spend alone cannot qualify a one-time buyer as loyal. Segments describe the final snapshot.",
        "{:,.0f}",
    )
    bars(
        read("Q44").set_index("decile").share_pct.rename(index=lambda n: f"Decile {n}"),
        "concentration",
        "Share of sales by spending decile",
        "Each group contains roughly one tenth of buyers. Decile 1 contains the highest spenders.",
        "{:.2f}%",
    )
    heat = (
        g.pivot(index="cohort", columns="age", values="retention").iloc[:, 1:13].dropna(how="all")
        * 100
    )
    ax = chart(
        "Monthly return rate by acquisition cohort · %",
        "Month 0 is excluded. White cells lack full follow-up. Colour saturates at 1%. Printed values are percentages.",
        True,
    )
    ax.figure.subplots_adjust(left=0.14, right=0.97, bottom=0.21, top=0.81)
    sns.heatmap(
        heat,
        ax=ax,
        annot=True,
        fmt=".2f",
        annot_kws={"size": 8},
        cmap=sns.light_palette(TEAL, as_cmap=True),
        vmin=0,
        vmax=1,
        linewidths=0.4,
        cbar=False,
    )
    ax.set_ylabel("First purchase")
    ax.set_xlabel("Months after acquisition")
    ax.tick_params(labelsize=9)
    save(ax, "retention")
    late = f.groupby("order_month").is_late.mean().loc["2017-01":]
    ax = chart(
        "Orders arriving after the promised date",
        "The rate changed sharply over time. Validate any proposed alert threshold on a later period.",
    )
    ax.plot(range(len(late)), late, color=RUST, marker="o", lw=2)
    ax.set_ylim(bottom=0)
    ax.yaxis.set_major_formatter(PercentFormatter(1))
    ax.set_xticks(range(0, len(late), 3), late.index[::3])
    save(ax, "delivery")
    d = read("Q46")
    ax = chart(
        "Mean review score by delay · 1 to 5",
        "Order-level mean scores decline across these buckets. This unadjusted comparison does not establish causality.",
    )
    b = ax.bar(
        ["On time", "1–3 days", "4–7 days", "8+ days"],
        d.mean_score,
        color=[TEAL, "#DC9766", "#D47146", RUST],
        width=0.64,
    )
    ax.bar_label(b, fmt="%.2f", padding=4)
    ax.set_ylim(0, 5)
    save(ax, "ratings")
    st = read("Q47")
    ax = chart(
        "Late delivery volume and rate by state",
        "SP leads in volume. RJ combines high volume with an above-average rate. Small states have less stable rates.",
    )
    ax.scatter(st.late_orders, st.late_pct, s=40 + st.eligible / 115, c=TEAL, alpha=0.8)
    ax.axhline(f.is_late.mean() * 100, color=RUST, ls="--")
    for row in st.query("late_orders>350 or late_pct>16").itertuples():
        ax.annotate(
            row.customer_state,
            (row.late_orders, row.late_pct),
            xytext=(4, 6),
            textcoords="offset points",
        )
    ax.set(
        xlabel="Late orders  •  area reflects eligible volume",
        ylabel="Late share (%)",
        ylim=(0, 24),
    )
    save(ax, "states")
    model = read("model_metrics")
    out = model.iloc[-1]
    ax = chart(
        "Precision and recall at the frozen alert threshold",
        "The lower holdout prevalence means that even a high-recall rule generates many false alerts.",
    )
    w = model[model.model == out.model]
    for n, (k, col) in enumerate([("precision", TEAL), ("recall", RUST)]):
        b = ax.bar(np.arange(2) + n * 0.34, w[k], width=0.31, color=col, label=k.title())
        ax.bar_label(b, labels=[f"{v:.1%}" for v in w[k]], padding=4)
    ax.set_xticks([0.17, 1.17], ["Validation", "Holdout"])
    ax.set_ylim(0, 1)
    ax.yaxis.set_major_formatter(PercentFormatter(1))
    ax.legend(loc="upper left")
    save(ax, "model")
    profile = (
        f[["revenue", "freight", "delivery_days", "review_score"]]
        .describe(percentiles=[0.25, 0.5, 0.75, 0.9, 0.95, 0.99])
        .T
    )
    score = f.review_score.value_counts().sort_index().rename_axis("Order mean").reset_index()
    exposure = g.query("age==1").dropna(subset=["retention"])
    comparison = r.assign(
        strict=r.segment.mask(
            r.segment.isin(["Loyal", "Champions"]) & (r.frequency < 3), "Repeat • two orders"
        )
    )
    delta = (
        pd.concat([r.segment.value_counts(), comparison.strict.value_counts()], axis=1)
        .fillna(0)
        .astype(int)
    )
    delta.columns = ["Current", "Three-order rule"]
    (DOC / "evidence.md").write_text(
        f"""# Analytical evidence

## Order distribution

{profile.to_markdown(floatfmt=".2f")}

Skew makes median basket value a useful companion to AOV. Sales use the sum of item prices.

## Repeat exposure

{c.repeat_90d.sum():,.0f} out of {c.repeat_90d.count():,} buyers with 90 complete days returned in that period ({c.repeat_90d.mean():.2%}). {c.repeat_90d.isna().sum():,} are censored. Among observed repeaters the median gap to purchase two was {c.return_days.median():g} days, including {(c.return_days == 0).sum():,} same-day repeats. These can include split baskets. The weighted next-calendar-month return rate was {exposure.active.sum() / exposure["size"].sum():.3%} ({exposure.active.sum():,}/{exposure["size"].sum():,}). A calendar month is a different window from 30 days.

## RFM sensitivity

{delta.to_markdown()}

The alternative requires three purchases for Loyal or Champions. It removes most buyers in those groups because second purchases are already uncommon. Keep the original two-order threshold and measure third orders separately.

## Rating distribution

{score.to_markdown(index=False)}

{reviews(f)}
""",
        encoding="utf8",
    )
    for name in [
        "model.md",
        "model_metrics.csv",
        "importance.csv",
        "quality.md",
        "quality.csv",
        "source.sha256",
        "Q37.csv",
        "Q38.csv",
        "Q40.csv",
        "Q41.csv",
        "Q42.csv",
        "Q44.csv",
        "Q45.csv",
        "Q46.csv",
        "Q47.csv",
        "cohorts.csv",
    ]:
        shutil.copy(OUT / name, DOC / name)
    for name in ["sales", "retention", "delivery"]:
        shutil.copy(OUT / (name + ".md"), DOC / (name + ".md"))


if __name__ == "__main__":
    main()
