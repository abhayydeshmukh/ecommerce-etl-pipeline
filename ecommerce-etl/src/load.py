"""LOAD step: create tables in PostgreSQL and insert data without duplicates."""
import logging

import pandas as pd
from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine

from src.config import SQL_DIR, get_database_url

logger = logging.getLogger(__name__)


def get_engine() -> Engine:
    """Create the SQLAlchemy engine (the connection manager)."""
    return create_engine(get_database_url())


def create_tables(engine: Engine) -> None:
    """Run sql/schema.sql. It uses CREATE TABLE IF NOT EXISTS, so it is safe to re-run."""
    schema = (SQL_DIR / "schema.sql").read_text()
    with engine.begin() as conn:  # engine.begin() = one transaction, auto-commit
        conn.exec_driver_sql(schema)
    logger.info("Database tables are ready")


def to_records(df: pd.DataFrame) -> list[dict]:
    """Convert a DataFrame into a list of dicts that psycopg2 understands.

    - Timestamps become plain dates
    - NaN / NA become None (which PostgreSQL stores as NULL)
    """
    df = df.copy()
    for col in df.select_dtypes(include="datetime").columns:
        df[col] = df[col].dt.date
    df = df.astype(object).where(df.notna(), None)
    return df.to_dict("records")


def count_rows(engine: Engine, table: str) -> int:
    with engine.connect() as conn:
        return conn.execute(text(f"SELECT COUNT(*) FROM {table}")).scalar_one()


def upsert(engine: Engine, table: str, df: pd.DataFrame, key: str, update: bool) -> None:
    """Insert rows; if the key already exists, update the row (dimensions) or skip it (sales).

    ON CONFLICT is what makes the pipeline idempotent: running it twice gives the same result.
    """
    columns = list(df.columns)
    col_list = ", ".join(columns)
    placeholders = ", ".join(f":{c}" for c in columns)

    if update:
        set_clause = ", ".join(f"{c} = EXCLUDED.{c}" for c in columns if c != key)
        conflict = f"ON CONFLICT ({key}) DO UPDATE SET {set_clause}"
    else:
        conflict = f"ON CONFLICT ({key}) DO NOTHING"

    sql = text(f"INSERT INTO {table} ({col_list}) VALUES ({placeholders}) {conflict}")

    before = count_rows(engine, table)
    with engine.begin() as conn:
        conn.execute(sql, to_records(df))
    after = count_rows(engine, table)

    logger.info(
        "Loaded %-9s: %d rows sent, %d new, %d already existed",
        table, len(df), after - before, len(df) - (after - before),
    )


def load_all(engine: Engine, customers: pd.DataFrame, products: pd.DataFrame, sales: pd.DataFrame) -> None:
    """Load order matters: parents (customers, products) first, then sales (foreign keys)."""
    upsert(engine, "customers", customers, key="customer_id", update=True)
    upsert(engine, "products", products, key="product_id", update=True)

    sales_columns = [
        "order_id", "customer_id", "product_id", "order_date", "order_month",
        "quantity", "unit_price", "discount_pct",
        "gross_amount", "discount_amount", "total_amount", "status",
    ]
    upsert(engine, "sales", sales[sales_columns], key="order_id", update=False)
