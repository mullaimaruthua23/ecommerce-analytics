"""Integration tests using an isolated, synthetic Olist extract."""

import io
import json
import os
from contextlib import redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase, mock

import pandas as pd

import test_pipeline
from build_master import build
from pipeline import main
from src.olist_analytics.customers import cohorts
from src.olist_analytics.prediction import features, windows
from src.olist_analytics.quality import cents, validate


class Contracts(TestCase):
    def setUp(self):
        fixture = test_pipeline.PipelineTests()
        fixture.setUp()
        d = fixture.data
        d["orders"]["order_approved_at"] = "2018-01-01"
        d["orders"]["order_delivered_carrier_date"] = "2018-01-02"
        d["customers"]["customer_zip_code_prefix"] = "01234"
        d["order_items"]["seller_id"] = "s"
        d["sellers"] = pd.DataFrame({"seller_id": ["s"], "seller_state": ["SP"]})
        for key in ["weight_g", "length_cm", "height_cm", "width_cm"]:
            d["products"]["product_" + key] = 10
        d["order_payments"]["payment_sequential"] = [1, 2]
        d["order_reviews"]["review_id"] = ["r1", "r2"]
        self.d = d

    def test_duplicate_order(self):
        self.d["orders"].loc[1, "order_id"] = "a"
        with self.assertRaisesRegex(ValueError, "duplicate"):
            validate(self.d)

    def test_missing_customer(self):
        self.d["customers"].loc[0, "customer_unique_id"] = None
        with self.assertRaisesRegex(ValueError, "customer_unique_id"):
            validate(self.d)

    def test_orphan_seller(self):
        self.d["order_items"].loc[0, "seller_id"] = "other"
        with self.assertRaisesRegex(ValueError, "orphan"):
            validate(self.d)

    def test_subcent(self):
        with self.assertRaises(ValueError):
            cents(pd.Series([1.001]))

    def test_grain_and_cents(self):
        self.d["order_items"]["price"] = [0.1, 0.2, 0.4]
        tables = build(self.d)
        self.assertEqual(len(tables["fact_items"]), 2)
        for key, col in [("fact_orders", "revenue"), ("fact_items", "price"), ("rfm", "monetary")]:
            self.assertEqual(cents(tables[key][col]).sum(), 30)

    def test_feature_contract(self):
        f = build(self.d)["fact_orders"]
        f["order_estimated_delivery_date"] = pd.Timestamp("2018-01-03")
        a = features(f)
        self.assertEqual(
            set(a),
            {
                "customer_state",
                "revenue",
                "freight",
                "n_items",
                "promise_days",
                "weekday",
                "hour",
                "month",
            },
        )
        pd.testing.assert_frame_equal(
            a, features(f.assign(review_score=1, is_late=1, delay_days=25, delivery_days=55))
        )

    def test_maturity_embargo(self):
        dates = pd.to_datetime(["2017-10-11", "2017-10-12", "2018-03-01", "2018-06-01"])
        f = pd.DataFrame(
            {
                "order_purchase_timestamp": dates,
                "order_delivered_customer_date": pd.to_datetime(
                    ["2018-01-01", "2018-02-01", "2018-03-10", "2018-06-10"]
                ),
            }
        )
        self.assertEqual([list(f.index[m]) for m in windows(f)], [[0], [2], [3]])

    def test_cohort_denominators(self):
        d = pd.to_datetime(["2018-01-01", "2018-01-02", "2018-02-10", "2018-02-15", "2018-05-10"])
        a = pd.DataFrame(
            dict(
                customer_unique_id=list("abaac"),
                order_id=range(5),
                revenue=[1] * 5,
                order_purchase_timestamp=d,
                order_month=d.strftime("%Y-%m"),
            )
        )
        result = cohorts(a)
        g = result["cohorts"]
        self.assertEqual(g.iloc[1].retention, 0.5)
        self.assertEqual(g.iloc[2].retention, 0)
        self.assertTrue(g.loc[g.order_month == "2018-05", "retention"].isna().all())
        self.assertEqual(g.revenue.sum(), 5)
        self.assertEqual(result["customer_value"].repeat_90d.count(), 2)

    @mock.patch.dict(os.environ, {"DATABASE_URL": "", "MYSQL_PASSWORD": ""})
    def test_rebuild_and_failed_refresh(self):
        with TemporaryDirectory() as tmp, redirect_stdout(io.StringIO()):
            raw = Path(tmp)
            out = raw / "out"
            for name, f in self.d.items():
                path = name if name.startswith("product_category") else "olist_" + name + "_dataset"
                f.to_csv(raw / (path + ".csv"), index=False)
            main(raw, out)
            old = (out / "fact_orders.csv").read_bytes()
            main(raw, out)
            self.assertEqual(old, (out / "fact_orders.csv").read_bytes())
            self.assertTrue((out / "Q43.csv").exists())
            (raw / "olist_orders_dataset.csv").unlink()
            with self.assertRaises(FileNotFoundError):
                main(raw, out)
            self.assertEqual(old, (out / "fact_orders.csv").read_bytes())

    def test_power_bi_bindings(self):
        root = Path("powerbi")
        model = json.loads((root / "Olist.SemanticModel/model.bim").read_text(encoding="utf8"))[
            "model"
        ]
        columns = {
            t["name"]: {x["name"] for x in t["columns"] + t.get("measures", [])}
            for t in model["tables"]
        }
        for rel in model["relationships"]:
            for side in ["from", "to"]:
                self.assertIn(rel[side + "Column"], columns[rel[side + "Table"]])
        pages = list(root.rglob("page.json"))
        self.assertEqual(len(pages), 4)
        for page in pages:
            visuals = list(page.parent.rglob("visual.json"))
            self.assertTrue(visuals)
            for p in visuals:
                v = json.loads(p.read_text(encoding="utf8"))
                pos = v["position"]
                self.assertLessEqual(pos["x"] + pos["width"], 1280)
                self.assertLessEqual(pos["y"] + pos["height"], 800)
                for role in v["visual"]["query"]["queryState"].values():
                    for projection in role["projections"]:
                        table, col = projection["queryRef"].split(".")
                        self.assertIn(col, columns[table])
