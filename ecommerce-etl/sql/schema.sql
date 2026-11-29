-- PostgreSQL schema for the E-Commerce ETL project.
-- Safe to run many times (IF NOT EXISTS).

CREATE TABLE IF NOT EXISTS customers (
    customer_id  VARCHAR(10) PRIMARY KEY,
    name         VARCHAR(100) NOT NULL,
    email        VARCHAR(150),
    city         VARCHAR(80),
    country      VARCHAR(80),
    signup_date  DATE
);

CREATE TABLE IF NOT EXISTS products (
    product_id    VARCHAR(10) PRIMARY KEY,
    product_name  VARCHAR(150) NOT NULL,
    category      VARCHAR(80)  NOT NULL,
    unit_price    NUMERIC(10, 2) NOT NULL CHECK (unit_price >= 0)
);

CREATE TABLE IF NOT EXISTS sales (
    order_id         VARCHAR(10) PRIMARY KEY,          -- PRIMARY KEY blocks duplicate orders
    customer_id      VARCHAR(10) NOT NULL REFERENCES customers (customer_id),
    product_id       VARCHAR(10) NOT NULL REFERENCES products (product_id),
    order_date       DATE        NOT NULL,
    order_month      CHAR(7)     NOT NULL,             -- 'YYYY-MM', handy for GROUP BY
    quantity         INTEGER     NOT NULL CHECK (quantity > 0),
    unit_price       NUMERIC(10, 2) NOT NULL,
    discount_pct     NUMERIC(5, 2)  NOT NULL DEFAULT 0 CHECK (discount_pct BETWEEN 0 AND 100),
    gross_amount     NUMERIC(12, 2) NOT NULL,          -- quantity * unit_price
    discount_amount  NUMERIC(12, 2) NOT NULL,
    total_amount     NUMERIC(12, 2) NOT NULL,          -- gross - discount
    status           VARCHAR(20) NOT NULL              -- Completed / Cancelled / Returned
);

-- Indexes speed up the joins and filters used in the analysis queries
CREATE INDEX IF NOT EXISTS idx_sales_customer ON sales (customer_id);
CREATE INDEX IF NOT EXISTS idx_sales_product  ON sales (product_id);
CREATE INDEX IF NOT EXISTS idx_sales_month    ON sales (order_month);
