"""Independent checks on the saved XLSX package and cached results against SQLite."""

import math
import re
import sqlite3
from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import ZipFile


def verify(path: Path, db: Path) -> None:
    with ZipFile(path) as book, sqlite3.connect(db) as conn:
        assert book.testzip() is None

        def sheet(n):
            return book.read(f"xl/worksheets/sheet{n}.xml")

        def rows(n):
            doc = ET.fromstring(sheet(n))
            assert not doc.findall(".//{*}c[@t='e']")
            return [
                {re.sub("[0-9]", "", c.get("r")): c.findtext("{*}v") for c in r.findall("{*}c")}
                for r in doc.findall(".//{*}row")
                if int(r.get("r")) >= 6
            ]

        def same(val, want):
            assert math.isclose(float(val), want, abs_tol=1e-6), (val, want)

        for path_in_zip in book.namelist():
            if (
                path_in_zip.endswith((".xml", ".rels"))
                and book.getinfo(path_in_zip).file_size < 2000000
            ):
                ET.fromstring(book.read(path_in_zip))
        for n, table, key in [(10, "fact_orders", "J"), (11, "fact_items", "F"), (12, "rfm", "C")]:
            content = sheet(n)
            count = conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
            assert content.count(b"<x:row ") == count + 4
            values = re.findall(
                rb'<x:c r="' + key.encode() + rb'[0-9]+" s="11" t="n"><x:v>([^<]+)', content
            )
            assert len(values) == count
            same(
                sum(round(float(x) * 100) for x in values) / 100,
                conn.execute("SELECT SUM(revenue) FROM fact_orders").fetchone()[0],
            )
        sql = """SELECT SUM(revenue),COUNT(*),AVG(revenue),COUNT(DISTINCT customer_unique_id),
         (SELECT AVG(frequency>1) FROM rfm),SUM(is_late),AVG(is_late),
         AVG(CASE WHEN is_late=0 THEN review_score END),AVG(CASE WHEN is_late=1 THEN review_score END)
         FROM fact_orders"""
        for row, want in zip(rows(2), [*conn.execute(sql).fetchone(), 0, 0], strict=True):
            same(row["B"], want)
        for n, query in [
            (3, "SELECT order_month,SUM(revenue),COUNT(*) FROM fact_orders GROUP BY order_month"),
            (
                4,
                "SELECT category,SUM(price),SUM(price)/(SELECT SUM(price) FROM fact_items),COUNT(*) FROM fact_items GROUP BY category",
            ),
            (
                6,
                "SELECT customer_state,COUNT(is_late),SUM(is_late),AVG(is_late) FROM fact_orders GROUP BY customer_state",
            ),
            (
                7,
                "SELECT segment,COUNT(*),SUM(monetary),AVG(monetary),SUM(frequency>1) FROM rfm GROUP BY segment",
            ),
        ]:
            by_key = {row["A"]: row for row in rows(n)}
            for key, *values in conn.execute(query):
                for k, val in enumerate(values):
                    same(by_key[key][chr(66 + k)], val)
        same(rows(13)[-1]["B"], float(rows(2)[0]["B"]))
        print(
            "Validated detail rows, sales, executive formulas, monthly values, categories, delivery, RFM and pivot total."
        )


if __name__ == "__main__":
    verify(Path("excel/Olist_Intelligence.xlsx"), Path("data/processed/olist.db"))
