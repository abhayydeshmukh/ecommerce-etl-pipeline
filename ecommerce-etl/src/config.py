"""Central configuration: folder paths and database connection settings."""
import os
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy.engine import URL

# Project root = the folder that contains main.py
BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
SQL_DIR = BASE_DIR / "sql"
OUTPUT_DIR = BASE_DIR / "output"

# Read variables from the .env file (if it exists) into the environment
load_dotenv(BASE_DIR / ".env")


def get_database_url() -> URL:
    """Build the PostgreSQL connection URL from environment variables.

    URL.create() safely handles special characters in the password.
    """
    password = os.getenv("DB_PASSWORD")
    if password is None:
        raise EnvironmentError(
            "DB_PASSWORD is not set. Copy .env.example to .env and fill it in."
        )
    return URL.create(
        drivername="postgresql+psycopg2",
        username=os.getenv("DB_USER", "postgres"),
        password=password,
        host=os.getenv("DB_HOST", "localhost"),
        port=int(os.getenv("DB_PORT", "5432")),
        database=os.getenv("DB_NAME", "ecommerce_db"),
    )
