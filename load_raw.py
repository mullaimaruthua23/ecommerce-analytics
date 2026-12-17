"""Shared database configuration and Olist source loader."""

import os
from datetime import date
from pathlib import Path

import pandas as pd
from dotenv import load_dotenv
from sqlalchemy import URL, create_engine, event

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


def get_engine():
    load_dotenv()
    url = os.getenv("DATABASE_URL")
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
                    return (
                        date.fromisoformat(end[:10]) - date.fromisoformat(start[:10])
                    ).days

            connection.create_function("DATEDIFF", 2, datediff)

    return engine


def read_sources():
    files = {
        name: RAW
        / (f"olist_{name}_dataset.csv" if name != SOURCES[-1] else f"{name}.csv")
        for name in SOURCES
    }
    missing = [str(path) for path in files.values() if not path.exists()]
    if missing:
        raise FileNotFoundError(
            "Extract the Olist archive first. Missing " + ", ".join(missing)
        )
    return {name: pd.read_csv(path) for name, path in files.items()}


def save_tables(engine, tables):
    for name, frame in tables.items():
        frame.to_sql(name, engine, if_exists="replace", index=False, chunksize=5000)
        print(name, len(frame))


def load_raw(engine, sources):
    save_tables(engine, {"raw_" + name: df for name, df in sources.items()})


if __name__ == "__main__":
    load_raw(get_engine(), read_sources())
