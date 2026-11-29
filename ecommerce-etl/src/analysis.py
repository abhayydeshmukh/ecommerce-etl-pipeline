"""ANALYSIS step: run the queries in sql/analysis_queries.sql."""
import logging
import re

import pandas as pd
from sqlalchemy.engine import Engine

from src.config import OUTPUT_DIR, SQL_DIR

logger = logging.getLogger(__name__)


def load_queries() -> dict[str, str]:
    """Split the SQL file into named queries.

    Each query starts with a comment like:  -- name: total_revenue
    """
    content = (SQL_DIR / "analysis_queries.sql").read_text()
    parts = re.split(r"^-- name:\s*(\w+)\s*$", content, flags=re.MULTILINE)
    # parts = [text_before, name1, sql1, name2, sql2, ...]
    return {parts[i]: parts[i + 1].strip() for i in range(1, len(parts), 2)}


def run_analysis(engine: Engine) -> dict[str, pd.DataFrame]:
    """Run every query, print it, and save it as output/<name>.csv."""
    results = {}
    for name, sql in load_queries().items():
        df = pd.read_sql_query(sql, engine)
        df.to_csv(OUTPUT_DIR / f"{name}.csv", index=False)
        results[name] = df
        logger.info("Query '%s' returned %d rows", name, len(df))
        print(f"\n=== {name} ===")
        print(df.to_string(index=False))
    return results
