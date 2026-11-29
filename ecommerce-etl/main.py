"""Run the whole E-Commerce ETL pipeline:  python main.py"""
import logging
import sys

from src import analysis, clean, extract, load, transform, visualize
from src.config import OUTPUT_DIR


def setup_logging() -> None:
    """Log to the console and to output/pipeline.log."""
    OUTPUT_DIR.mkdir(exist_ok=True)
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)-7s | %(message)s",
        datefmt="%H:%M:%S",
        handlers=[logging.StreamHandler(), logging.FileHandler(OUTPUT_DIR / "pipeline.log", mode="w")],
    )
    logging.getLogger("matplotlib").setLevel(logging.WARNING)  # hide noisy library messages


def run_pipeline() -> None:
    log = logging.getLogger("pipeline")

    log.info("STEP 1/5  Extract")
    raw_customers, raw_products, raw_sales = extract.extract_all()

    log.info("STEP 2/5  Clean")
    customers = clean.clean_customers(raw_customers)
    products = clean.clean_products(raw_products)
    sales = clean.clean_sales(raw_sales, customers, products)

    log.info("STEP 3/5  Transform")
    sales = transform.add_derived_columns(sales)
    merged = transform.merge_datasets(sales, customers, products)
    for name, summary in transform.build_summaries(merged).items():
        summary.to_csv(OUTPUT_DIR / f"{name}.csv", index=False)
    merged.to_csv(OUTPUT_DIR / "sales_enriched.csv", index=False)

    log.info("STEP 4/5  Load into PostgreSQL")
    engine = load.get_engine()
    load.create_tables(engine)
    load.load_all(engine, customers, products, sales)

    log.info("STEP 5/5  Analyse and visualise")
    results = analysis.run_analysis(engine)
    visualize.create_charts(results)

    log.info("Pipeline finished successfully. Check the output/ folder.")


def main() -> int:
    setup_logging()
    try:
        run_pipeline()
        return 0
    except Exception:  # log the full error, then exit with a failure code
        logging.getLogger("pipeline").exception("Pipeline failed")
        return 1


if __name__ == "__main__":
    sys.exit(main())
