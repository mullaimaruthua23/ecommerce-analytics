"""Shared database configuration and Olist source loader."""

import logging
import os
from datetime import date
from pathlib import Path

import pandas as pd
from dotenv import load_dotenv
from sqlalchemy import URL, create_engine, event
from sqlalchemy.engine import Engine

from src.olist_analytics.quality import Tables, validate

RAW = Path("data/raw")
OUT = Path("data/processed")
SOURCES = (
    "orders",
    "customers",
    "order_items",
    "order_payments",
    "order_reviews",
    "products",
    "sellers",
    "product_category_name_translation",
)


def get_engine(override: str | None = None) -> Engine:
    load_dotenv()
    url = override or os.getenv("DATABASE_URL")
    if not url and os.getenv("MYSQL_PASSWORD"):
        url = URL.create(
            "mysql+pymysql",
            username=os.getenv("MYSQL_USER", "root"),
            password=os.environ["MYSQL_PASSWORD"],
            host="localhost",
            database="olist",
        )
    OUT.mkdir(parents=True, exist_ok=True)
    engine = create_engine(url or "sqlite:///data/processed/olist.db")
    if engine.dialect.name == "sqlite":

        @event.listens_for(engine, "connect")
        def register_dates(connection, _):
            def datediff(end, start):
                if end and start:
                    return (date.fromisoformat(end[:10]) - date.fromisoformat(start[:10])).days

            connection.create_function("DATEDIFF", 2, datediff)

    return engine


def read_sources(raw: Path = RAW) -> Tables:
    """Load eight CSVs preserving postal prefixes and validate before any writes."""
    files = {
        name: raw / (f"olist_{name}_dataset.csv" if name != SOURCES[-1] else f"{name}.csv")
        for name in SOURCES
    }
    missing = [str(path) for path in files.values() if not path.exists()]
    if missing:
        raise FileNotFoundError("Extract the Olist archive first. Missing " + ", ".join(missing))
    data = {
        name: pd.read_csv(
            path, dtype={k: "str" for k in ["customer_zip_code_prefix", "seller_zip_code_prefix"]}
        )
        for name, path in files.items()
    }
    validate(data)
    return data


def save_tables(engine: Engine, tables: Tables) -> None:
    for name, frame in tables.items():
        frame.to_sql(name, engine, if_exists="replace", index=False, chunksize=5000)
        logging.info("%s: %d rows", name, len(frame))


def load_raw(engine: Engine, sources: Tables) -> None:
    save_tables(engine, {"raw_" + name: df for name, df in sources.items()})


if __name__ == "__main__":
    load_raw(get_engine(), read_sources())
