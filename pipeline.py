"""Run from the repository root after extracting the Olist archive."""

import re
from pathlib import Path

from build_master import build, publish
from dashboard import dashboard
from load_raw import OUT, get_engine, load_raw, read_sources
from run_audit import split_queries, write_report


def main():
    sources = read_sources()
    tables = build(sources)
    engine = get_engine()
    load_raw(engine, sources)
    publish(engine, tables)
    dashboard(tables["fact_orders"], OUT / "dashboard.svg")
    indexes = Path("sql/00_indexes.sql").read_text()
    if engine.dialect.name == "sqlite":
        indexes = indexes.replace("(32)", "")
    with engine.begin() as conn:
        for statement in re.sub(r"(?m)^--.*", "", indexes).split(";"):
            if statement.strip():
                conn.exec_driver_sql(statement)
    for name in ["analysis", "data_quality"]:
        path = Path("sql") / f"{name}.sql"
        write_report(
            engine,
            split_queries(path.read_text(encoding="utf-8")),
            path,
            OUT / f"{name}.md",
        )


if __name__ == "__main__":
    main()
