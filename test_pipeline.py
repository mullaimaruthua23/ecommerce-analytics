"""Small offline regression cases. No CSV files or credentials needed."""

import unittest
from pathlib import Path

import pandas as pd
from sqlalchemy import create_engine

from build_master import build, customer_segments
from run_audit import run_query, split_queries


class PipelineTests(unittest.TestCase):
    def setUp(self):
        self.data = {
            "orders": pd.DataFrame(
                {
                    "order_id": ["a", "b", "c"],
                    "customer_id": ["u"] * 3,
                    "order_status": ["delivered", "canceled", "delivered"],
                    "order_purchase_timestamp": ["2018-01-01"] * 3,
                    "order_delivered_customer_date": [
                        "2018-01-03 23:00",
                        "2018-01-02 00:00",
                        None,
                    ],
                    "order_estimated_delivery_date": ["2018-01-03"] * 3,
                }
            ),
            "customers": pd.DataFrame(
                [["u", "person", "city", "SP"]],
                columns=[
                    "customer_id",
                    "customer_unique_id",
                    "customer_city",
                    "customer_state",
                ],
            ),
            "order_items": pd.DataFrame(
                [["a", 1, "p", 10, 2], ["a", 2, "p", 15, 3], ["b", 1, "p", 25, 0]],
                columns=[
                    "order_id",
                    "order_item_id",
                    "product_id",
                    "price",
                    "freight_value",
                ],
            ),
            "order_payments": pd.DataFrame(
                [["a", 20, "card"], ["a", 10, "voucher"]],
                columns=["order_id", "payment_value", "payment_type"],
            ),
            "order_reviews": pd.DataFrame(
                {"order_id": ["a", "a"], "review_score": [3, 5]}
            ),
            "products": pd.DataFrame(
                {"product_id": ["p"], "product_category_name": ["x"]}
            ),
            "product_category_name_translation": pd.DataFrame(
                {
                    "product_category_name": ["y"],
                    "product_category_name_english": ["other"],
                }
            ),
        }

    def test_multiple_reviews_payments_and_items(self):
        tables = build(self.data)
        orders = tables["fact_orders"]
        self.assertEqual(orders.order_id.tolist(), ["a"])
        row = orders.iloc[0]
        self.assertEqual((row.revenue, row.freight, row.payment_value), (25, 5, 30))
        self.assertEqual(
            (row.payment_type, row.review_score, row.is_late), ("mixed", 4, 0)
        )
        self.assertEqual(tables["fact_items"].category.tolist(), ["unknown", "unknown"])
        self.assertEqual(tables["rfm"].monetary.tolist(), [25])

    def test_missing_estimate(self):
        self.data["orders"].loc[0, "order_estimated_delivery_date"] = None
        self.assertTrue(build(self.data)["fact_orders"].is_late.isna().all())

    def test_duplicate_line_rejected(self):
        self.data["order_items"].loc[1, "order_item_id"] = 1
        with self.assertRaisesRegex(ValueError, "Duplicate order line"):
            build(self.data)

    def test_segment_ties_and_repeat_threshold(self):
        orders = pd.DataFrame(
            {
                "customer_unique_id": list("abcdeeff"),
                "order_purchase_timestamp": pd.to_datetime(
                    ["2018-01-01"] * 3 + ["2018-02-01"] * 5
                ),
                "order_id": range(8),
                "revenue": [5, 5, 5, 100, 50, 50, 50, 50],
            }
        )
        result = customer_segments(orders).set_index("customer_unique_id")
        self.assertEqual(result.loc["d", "segment"], "New / Recent")
        self.assertEqual(result.loc["e", "segment"], "Champions")
        self.assertEqual(result.loc["d", "m_score"], result.loc["f", "m_score"])

    def test_month_gap_and_year_boundary(self):
        engine = create_engine("sqlite://")
        pd.DataFrame(
            {"order_month": ["2017-10", "2017-12", "2018-01"], "revenue": [10, 20, 30]}
        ).to_sql("fact_orders", engine, index=False)
        query = split_queries(Path("sql/analysis.sql").read_text(encoding="utf-8"))[2][
            2
        ]
        frame, _ = run_query(engine, query)
        self.assertTrue(pd.isna(frame.mom_growth_pct.iloc[1]))
        self.assertEqual(frame.mom_growth_pct.iloc[2], 50)
