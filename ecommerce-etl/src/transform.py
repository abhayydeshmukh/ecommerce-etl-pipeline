"""TRANSFORM step: derived columns, merging datasets and simple aggregations."""
import logging

import pandas as pd

logger = logging.getLogger(__name__)


def add_derived_columns(sales: pd.DataFrame) -> pd.DataFrame:
    """Calculate the revenue columns and the order month."""
    df = sales.copy()
    df["gross_amount"] = df["quantity"] * df["unit_price"]                 # before discount
    df["discount_amount"] = df["gross_amount"] * df["discount_pct"] / 100  # money discounted
    df["total_amount"] = df["gross_amount"] - df["discount_amount"]        # what the customer pays
    df[["gross_amount", "discount_amount", "total_amount"]] = df[
        ["gross_amount", "discount_amount", "total_amount"]
    ].round(2)
    df["order_month"] = df["order_date"].dt.strftime("%Y-%m")              # e.g. '2024-03'
    logger.info("Added derived columns (gross, discount, total, order_month)")
    return df


def merge_datasets(sales: pd.DataFrame, customers: pd.DataFrame, products: pd.DataFrame) -> pd.DataFrame:
    """Join sales with customer and product details into one wide table."""
    merged = sales.merge(
        customers[["customer_id", "name", "city", "country"]], on="customer_id", how="left"
    ).merge(
        products[["product_id", "product_name", "category"]], on="product_id", how="left"
    )
    logger.info("Merged sales + customers + products -> %d rows, %d columns", *merged.shape)
    return merged


def build_summaries(merged: pd.DataFrame) -> dict[str, pd.DataFrame]:
    """Basic aggregations with Pandas (only 'Completed' orders count as revenue)."""
    completed = merged[merged["status"] == "Completed"]

    return {
        "pandas_revenue_by_country": completed.groupby("country", as_index=False)["total_amount"]
        .sum().sort_values("total_amount", ascending=False),
        "pandas_orders_by_status": merged.groupby("status", as_index=False).size(),
    }
