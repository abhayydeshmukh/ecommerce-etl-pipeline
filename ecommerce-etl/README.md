# E-Commerce Sales ETL Pipeline

A beginner-friendly data engineering project. It reads messy e-commerce CSV files, cleans and
transforms them with **Pandas**, loads them into **PostgreSQL**, answers business questions with
**SQL**, and draws charts with **Matplotlib**. One command runs everything: `python main.py`.

**Stack:** Python 3.10+ · Pandas · SQLAlchemy + psycopg2 · PostgreSQL · Matplotlib
(no Airflow, Spark, Kafka, Docker or cloud services)

---

## 1. Architecture

```
 data/*.csv  ──►  EXTRACT  ──►  CLEAN  ──►  TRANSFORM  ──►  LOAD  ──►  ANALYSE ──► VISUALISE
 (raw, messy)    extract.py    clean.py    transform.py    load.py    analysis.py   visualize.py
                                                             │             │             │
                                                             ▼             ▼             ▼
                                                        PostgreSQL     output/*.csv   output/*.png
                                                        (schema.sql)   (query results)  (charts)
```

| Step | File | What it does |
|------|------|--------------|
| Extract | `src/extract.py` | Reads `customers.csv`, `products.csv`, `sales.csv` as text |
| Clean | `src/clean.py` | Missing values, duplicates, inconsistent formats, data types, invalid references |
| Transform | `src/transform.py` | Derived columns (`gross_amount`, `discount_amount`, `total_amount`, `order_month`), merge of the 3 datasets, Pandas aggregations |
| Load | `src/load.py` | Creates tables from `sql/schema.sql`, upserts data (no duplicates on re-run) |
| Analyse | `src/analysis.py` | Runs every query in `sql/analysis_queries.sql`, saves results to CSV |
| Visualise | `src/visualize.py` | Monthly revenue line chart, top-products bar chart |

`main.py` simply calls these steps in order, with logging and error handling.

## 2. Folder structure

```
ecommerce-etl/
├── main.py                    # entry point: python main.py
├── requirements.txt
├── .env.example               # copy to .env and add your DB password
├── README.md
├── data/                      # sample (intentionally messy) CSV inputs
│   ├── customers.csv
│   ├── products.csv
│   └── sales.csv
├── src/
│   ├── config.py              # paths + DB settings from environment variables
│   ├── extract.py
│   ├── clean.py
│   ├── transform.py
│   ├── load.py
│   ├── analysis.py
│   ├── visualize.py
│   └── generate_sample_data.py  # recreates the sample CSVs (optional)
├── sql/
│   ├── schema.sql             # CREATE TABLE statements
│   └── analysis_queries.sql   # 5 business queries
└── output/                    # generated: charts, query CSVs, pipeline.log
```

## 3. Setup

### Step 1 – Install PostgreSQL
Install from https://www.postgresql.org/download/ (Windows/macOS installers, or
`sudo apt install postgresql` on Ubuntu). Remember the password you set for the `postgres` user.

### Step 2 – Create the database
```bash
psql -U postgres -c "CREATE DATABASE ecommerce_db;"
```
(Or use pgAdmin → right-click *Databases* → *Create*.) The pipeline creates the **tables**
itself; only the empty database must exist.

### Step 3 – Python environment
```bash
python -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### Step 4 – Configure credentials
```bash
cp .env.example .env              # Windows: copy .env.example .env
```
Edit `.env` and set `DB_PASSWORD` (and the other values if yours differ). `.env` is git-ignored,
so your password is never committed.

### Step 5 – Run
```bash
python main.py
```
You will see each step logged, the SQL results printed, and files appear in `output/`.

## 4. Sample data (and what gets cleaned)

The CSVs in `data/` are deliberately dirty so the cleaning code has real work to do:

| Problem in raw data | How it is handled |
|---|---|
| Duplicate customers / duplicate order rows | `drop_duplicates` on exact rows, then on the ID |
| `c050` vs `C050`, extra spaces in IDs | IDs trimmed and upper-cased |
| Dates like `2024-03-05`, `03/05/2024`, `Mar 05, 2024` | `pd.to_datetime(format="mixed")` |
| Prices like `$59.99` | `$` and `,` stripped, converted to numbers |
| Missing product price | Filled with median price of the category |
| Missing sales unit price | Looked up from the products table |
| Missing discount | Set to 0 (no discount) |
| Missing quantity / customer ID / date | Row dropped and counted in the log |
| Order for an unknown product (`P999`) | Row dropped (would break the foreign key) |
| `completed`, `COMPLETED`, `Completed` | Standardised to `Completed` |
| `electronics`, `ELECTRONICS ` | Standardised to `Electronics` |
| Missing city / email | Replaced with `Unknown` |

Regenerate the same data any time with `python -m src.generate_sample_data`.
To use your own data, replace the three CSVs (keep the column names).

## 5. Database schema (`sql/schema.sql`)

```
customers (customer_id PK, name, email, city, country, signup_date)
products  (product_id PK, product_name, category, unit_price)
sales     (order_id PK, customer_id FK, product_id FK, order_date, order_month,
           quantity, unit_price, discount_pct,
           gross_amount, discount_amount, total_amount, status)
```
This is a small **star-like schema**: `sales` is the fact table; `customers` and `products` are
dimensions. Indexes exist on the columns used for joins and grouping.

## 6. How duplicates are avoided on re-runs

Each `INSERT` uses PostgreSQL's `ON CONFLICT` on the primary key:

* `sales` → `ON CONFLICT (order_id) DO NOTHING` (an order is never inserted twice)
* `customers`, `products` → `ON CONFLICT ... DO UPDATE` (corrections to a customer or price are applied)

Run `python main.py` twice: the log shows `0 new, N already existed` the second time. This
property (running again gives the same result) is called **idempotency**.

## 7. SQL analysis (`sql/analysis_queries.sql`)

Only orders with status `Completed` count as revenue.

| Query name | Question answered |
|---|---|
| `total_revenue` | How much revenue, orders, units and average order value? |
| `monthly_sales` | Revenue and orders per month |
| `top_products` | Which 10 products sell the most units? |
| `top_customers` | Which 10 customers spend the most? |
| `category_revenue` | Revenue and % share per category (uses a window function) |

Each result is printed and saved as `output/<query_name>.csv`. You can also run any query
manually in `psql` or pgAdmin.

## 8. Output files

| File | Content |
|---|---|
| `output/monthly_revenue.png` | Line chart of monthly revenue |
| `output/top_products.png` | Bar chart of top-selling products |
| `output/*.csv` | SQL query results, merged dataset (`sales_enriched.csv`), Pandas summaries |
| `output/pipeline.log` | Log of the last run |

Results on the included sample data: 485 clean orders loaded (from 518 raw rows),
408 completed orders, total revenue ≈ **28,034.84**, best month October 2024.

## 9. Troubleshooting

| Error | Fix |
|---|---|
| `DB_PASSWORD is not set` | Create `.env` from `.env.example` |
| `password authentication failed` | Wrong password in `.env` |
| `database "ecommerce_db" does not exist` | Run the `CREATE DATABASE` command in Step 2 |
| `connection refused` | PostgreSQL is not running, or `DB_HOST`/`DB_PORT` is wrong |
| `ModuleNotFoundError` | Activate the virtual environment and run `pip install -r requirements.txt` |

## 10. Interview talking points

* **Why ETL, not ELT?** Data is small and messy; cleaning in Pandas before loading keeps the DB tidy.
  With much larger data you would load raw data first and transform with SQL (ELT).
* **Idempotency:** primary keys + `ON CONFLICT` make re-runs safe.
* **Data quality:** bad rows are dropped *and logged* with counts, never silently ignored.
* **Why `dtype=str` on read?** To stop Pandas guessing types and hiding problems like `$59.99`.
* **Separation of concerns:** one module per ETL stage; SQL lives in `.sql` files, not Python strings.
* **Security:** credentials come from environment variables, `.env` is git-ignored.
* **Possible improvements:** unit tests with `pytest`, incremental loads by date, a rejected-rows
  table instead of dropping, scheduling with cron, data-quality checks with Great Expectations.
