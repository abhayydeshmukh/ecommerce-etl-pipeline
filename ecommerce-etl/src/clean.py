"""CLEAN step: fix missing values, duplicates, formats and data types."""
import logging

import pandas as pd

logger = logging.getLogger(__name__)


# ---------- small helpers ----------
def to_number(series: pd.Series) -> pd.Series:
    """Turn messy text such as '$1,299.50' into a float. Bad values become NaN."""
    cleaned = series.astype("string").str.replace(r"[$,]", "", regex=True).str.strip()
    return pd.to_numeric(cleaned, errors="coerce")


def to_date(series: pd.Series) -> pd.Series:
    """Parse dates written in different formats (2024-03-05, 03/05/2024, Mar 5, 2024)."""
    return pd.to_datetime(series, format="mixed", errors="coerce")


def clean_text_id(series: pd.Series) -> pd.Series:
    """Standardise IDs: remove spaces and make them upper-case ('  c001 ' -> 'C001')."""
    return series.astype("string").str.strip().str.upper()


# ---------- customers ----------
def clean_customers(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df.columns = df.columns.str.strip().str.lower()
    rows_before = len(df)

    df["customer_id"] = clean_text_id(df["customer_id"])
    df = df.dropna(subset=["customer_id"])  # an ID is mandatory

    # Standardise text formats
    df["name"] = df["name"].str.strip().str.title()
    df["email"] = df["email"].str.strip().str.lower()
    df["city"] = df["city"].str.strip().str.title()
    # Title-case would turn "UK" into "Uk", so map known abbreviations first
    country_fixes = {"usa": "USA", "us": "USA", "uk": "UK"}
    country = df["country"].str.strip().str.lower()
    df["country"] = country.map(country_fixes).fillna(country.str.title())

    # Handle missing values with clear placeholders
    df["name"] = df["name"].fillna("Unknown")
    df["email"] = df["email"].fillna("unknown")
    df["city"] = df["city"].fillna("Unknown")
    df["country"] = df["country"].fillna("Unknown")

    df["signup_date"] = to_date(df["signup_date"])

    # Remove duplicate customers (same ID), keep the first one
    df = df.drop_duplicates(subset="customer_id", keep="first")

    logger.info("Cleaned customers: %d -> %d rows", rows_before, len(df))
    return df.reset_index(drop=True)


# ---------- products ----------
def clean_products(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df.columns = df.columns.str.strip().str.lower()
    rows_before = len(df)

    df["product_id"] = clean_text_id(df["product_id"])
    df = df.dropna(subset=["product_id"])

    df["product_name"] = df["product_name"].str.strip()
    # 'electronics', 'ELECTRONICS ' and 'Electronics' all become 'Electronics'
    df["category"] = df["category"].str.strip().str.title().fillna("Unknown")

    df["unit_price"] = to_number(df["unit_price"])
    # Missing price -> use the median price of the same category
    category_median = df.groupby("category")["unit_price"].transform("median")
    missing = df["unit_price"].isna().sum()
    df["unit_price"] = df["unit_price"].fillna(category_median)
    df = df.dropna(subset=["unit_price"])  # still missing? cannot repair it
    if missing:
        logger.warning("Filled %d missing product price(s) with category median", missing)

    df = df.drop_duplicates(subset="product_id", keep="first")

    logger.info("Cleaned products: %d -> %d rows", rows_before, len(df))
    return df.reset_index(drop=True)


# ---------- sales ----------
def clean_sales(sales: pd.DataFrame, customers: pd.DataFrame, products: pd.DataFrame) -> pd.DataFrame:
    """Clean the sales table. Needs the clean customers/products to validate references."""
    df = sales.copy()
    df.columns = df.columns.str.strip().str.lower()
    rows_before = len(df)

    # 1. Duplicates: exact duplicate rows, then duplicate order IDs
    for col in ["order_id", "customer_id", "product_id"]:
        df[col] = clean_text_id(df[col])
    df = df.drop_duplicates()
    df = df.drop_duplicates(subset="order_id", keep="first")

    # 2. Fix data types / formats (bad values become NaN / NaT)
    df["order_date"] = to_date(df["order_date"])
    df["quantity"] = to_number(df["quantity"])
    df["unit_price"] = to_number(df["unit_price"])
    df["discount_pct"] = to_number(df["discount_pct"])
    df["status"] = df["status"].str.strip().str.title().fillna("Unknown")

    # 3. Missing values
    df["discount_pct"] = df["discount_pct"].fillna(0).clip(0, 100)  # no discount, valid range
    price_lookup = products.set_index("product_id")["unit_price"]
    df["unit_price"] = df["unit_price"].fillna(df["product_id"].map(price_lookup))

    # 4. Drop rows we cannot trust (and log how many)
    required = ["order_id", "customer_id", "product_id", "order_date", "quantity", "unit_price"]
    bad_required = df[required].isna().any(axis=1)
    bad_quantity = df["quantity"].fillna(0) <= 0
    bad_customer = ~df["customer_id"].isin(customers["customer_id"])
    bad_product = ~df["product_id"].isin(products["product_id"])
    invalid = bad_required | bad_quantity | bad_customer | bad_product
    if invalid.any():
        logger.warning(
            "Dropping %d invalid sales rows (missing=%d, bad qty=%d, unknown customer=%d, unknown product=%d)",
            invalid.sum(), bad_required.sum(), bad_quantity.sum(), bad_customer.sum(), bad_product.sum(),
        )
    df = df[~invalid].copy()

    df["quantity"] = df["quantity"].astype(int)  # safe now: no NaN left
    logger.info("Cleaned sales: %d -> %d rows", rows_before, len(df))
    return df.reset_index(drop=True)
