"""EXTRACT step: read the raw CSV files into Pandas DataFrames."""
import logging

import pandas as pd

from src.config import DATA_DIR

logger = logging.getLogger(__name__)


def read_csv_file(filename: str) -> pd.DataFrame:
    """Read one CSV file from the data/ folder.

    dtype=str keeps everything as text, so messy values such as "$12.50"
    are not silently mangled. We convert types ourselves in the cleaning step.
    """
    path = DATA_DIR / filename
    if not path.exists():
        raise FileNotFoundError(
            f"{path} not found. Run `python -m src.generate_sample_data` to create it."
        )
    df = pd.read_csv(path, dtype=str)
    logger.info("Extracted %-14s -> %d rows, %d columns", filename, len(df), df.shape[1])
    return df


def extract_all() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Return (customers, products, sales) raw DataFrames."""
    customers = read_csv_file("customers.csv")
    products = read_csv_file("products.csv")
    sales = read_csv_file("sales.csv")
    return customers, products, sales
