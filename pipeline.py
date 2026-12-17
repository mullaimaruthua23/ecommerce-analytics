"""Stage a complete analytical build before publishing local files."""

import hashlib
import logging
import os
import re
from pathlib import Path
from tempfile import TemporaryDirectory

import pandas as pd
from dotenv import load_dotenv
from sqlalchemy import text
from sqlalchemy.engine import Engine

from build_master import build, publish
from dashboard import dashboard
from load_raw import OUT, RAW, get_engine, load_raw, read_sources
from run_audit import split_queries, write_report
from src.olist_analytics.bi import export_bi
from src.olist_analytics.customers import cohorts
from src.olist_analytics.quality import cents, exclusions, quality, report


def run_sql(engine: Engine, tmp: Path, grid: pd.DataFrame) -> None:
    """Run all numbered queries and reconcile independent SQL calculations."""
    indexes = Path("sql/00_indexes.sql").read_text()
    if engine.dialect.name == "sqlite":
        indexes = re.sub(r"\((?:32|7)\)", "", indexes)
    with engine.begin() as conn:
        for statement in re.sub(r"(?m)^--.*", "", indexes).split(";"):
            if statement.strip():
                conn.exec_driver_sql(statement)
    for path in sorted(Path("sql").rglob("*.sql")):
        if path.name == "00_indexes.sql":
            continue
        queries = split_queries(path.read_text(encoding="utf-8"))
        write_report(engine, queries, path, tmp / (path.stem + ".md"))
        for name, _, sql in queries:
            if int(name[1:]) >= 37 or name == "Q32":
                result = pd.read_sql(text(sql), engine)
                result.to_csv(tmp / (name + ".csv"), index=False)
                if name == "Q32" and len(set(cents(result.iloc[0]))) != 1:
                    raise ValueError("SQL revenue mismatch")
                if name == "Q43":
                    result["retention"] = pd.to_numeric(result["retention"])
                    expected = grid.rename(columns={"size": "cohort_size"})[result.columns]
                    pd.testing.assert_frame_equal(
                        expected.reset_index(drop=True),
                        result,
                        check_dtype=False,
                        rtol=0,
                        atol=1e-8,
                    )


def main(raw: Path = RAW, out: Path = OUT) -> None:
    """An explicit external database must be a dedicated, disposable schema."""
    load_dotenv()
    external = bool(os.getenv("DATABASE_URL") or os.getenv("MYSQL_PASSWORD"))
    if external and os.getenv("ALLOW_DB_REPLACE") != "1":
        raise ValueError("Use a dedicated database and set ALLOW_DB_REPLACE=1")
    out.mkdir(exist_ok=True, parents=True)
    with TemporaryDirectory(dir=out, prefix=".stage-") as work:
        tmp = Path(work)
        sources = read_sources(raw)
        tables = build(sources)
        ledger = exclusions(sources)
        checks = quality(sources, tables, ledger)
        report(checks, tmp / "quality.md")
        ledger.to_csv(tmp / "exclusions.csv", index=False)
        checks.to_csv(tmp / "quality.csv", index=False)
        tables.update(cohorts(tables["fact_orders"]))
        export_bi({**tables, "raw_sellers": sources["sellers"]}, tmp)
        dashboard(tables["fact_orders"], tmp / "dashboard.svg")
        engine = get_engine(None if external else f"sqlite:///{tmp}/olist.db")
        try:
            load_raw(engine, sources)
            publish(engine, tables, tmp)
            run_sql(engine, tmp, tables["cohorts"])
        finally:
            engine.dispose()
        (tmp / "source.sha256").write_text(
            "".join(
                f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.name}\n"
                for p in sorted(raw.glob("*.csv"))
            )
        )
        for file in tmp.iterdir():
            file.replace(out / file.name)
        (out / "failure.txt").unlink(missing_ok=True)
        logging.info("Published validated files to %s", out)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    try:
        main()
    except Exception as exc:
        logging.exception("Refresh stopped")
        OUT.mkdir(exist_ok=True, parents=True)
        (OUT / "failure.txt").write_text(
            f"Check: pipeline | Expected: successful build | Actual: {type(exc).__name__} | critical | FAIL | stale results | inspect local logs and correct inputs"
        )
        raise
