"""VISUALIZE step: simple Matplotlib charts saved to output/."""
import logging

import matplotlib

matplotlib.use("Agg")  # draw to files only; no window needed
import matplotlib.pyplot as plt
import pandas as pd

from src.config import OUTPUT_DIR

logger = logging.getLogger(__name__)


def plot_monthly_revenue(monthly: pd.DataFrame) -> None:
    fig, ax = plt.subplots(figsize=(10, 5))
    ax.plot(monthly["order_month"], monthly["revenue"], marker="o", color="#2a6fdb")
    ax.set_title("Monthly Revenue")
    ax.set_xlabel("Month")
    ax.set_ylabel("Revenue")
    ax.grid(alpha=0.3)
    plt.xticks(rotation=45)
    fig.tight_layout()
    fig.savefig(OUTPUT_DIR / "monthly_revenue.png", dpi=120)
    plt.close(fig)
    logger.info("Saved chart: monthly_revenue.png")


def plot_top_products(top_products: pd.DataFrame) -> None:
    data = top_products.sort_values("units_sold")  # smallest first so the biggest is on top
    fig, ax = plt.subplots(figsize=(10, 5))
    ax.barh(data["product_name"], data["units_sold"], color="#2a9d8f")
    ax.set_title("Top-Selling Products (units sold)")
    ax.set_xlabel("Units sold")
    fig.tight_layout()
    fig.savefig(OUTPUT_DIR / "top_products.png", dpi=120)
    plt.close(fig)
    logger.info("Saved chart: top_products.png")


def create_charts(results: dict[str, pd.DataFrame]) -> None:
    plot_monthly_revenue(results["monthly_sales"])
    plot_top_products(results["top_products"])
