"""Create realistic-but-messy sample CSV files in data/.

Run with:  python -m src.generate_sample_data
The data is intentionally dirty (duplicates, missing values, mixed formats)
so the cleaning step has real work to do. A fixed random seed makes it repeatable.
"""
import random
from datetime import date, timedelta

import pandas as pd

from src.config import DATA_DIR

random.seed(42)

FIRST = ["Aarav", "Priya", "Rohan", "Sneha", "Liam", "Emma", "Noah", "Olivia", "Mateo", "Sofia",
         "Arjun", "Ananya", "James", "Ava", "Lucas", "Mia", "Vikram", "Isha", "Ethan", "Zoe"]
LAST = ["Sharma", "Patel", "Singh", "Mehta", "Smith", "Johnson", "Brown", "Garcia", "Khan", "Nair",
        "Miller", "Davis", "Wilson", "Reddy", "Taylor"]
LOCATIONS = [("Pune", "India"), ("Mumbai", "India"), ("Bengaluru", "India"), ("Delhi", "India"),
             ("New York", "USA"), ("Austin", "USA"), ("Seattle", "USA"),
             ("London", "UK"), ("Manchester", "UK"), ("Toronto", "Canada")]

PRODUCTS = [  # (name, category, price)
    ("Wireless Earbuds", "Electronics", 59.99), ("Smartphone Case", "Electronics", 14.99),
    ("Bluetooth Speaker", "Electronics", 39.50), ("USB-C Charger", "Electronics", 24.99),
    ("Laptop Stand", "Electronics", 34.00),
    ("Running Shoes", "Footwear", 79.00), ("Leather Sandals", "Footwear", 45.00),
    ("Cotton T-Shirt", "Clothing", 19.99), ("Denim Jacket", "Clothing", 69.90),
    ("Yoga Pants", "Clothing", 34.50), ("Winter Hoodie", "Clothing", 49.99),
    ("Ceramic Mug Set", "Home & Kitchen", 22.00), ("Air Fryer", "Home & Kitchen", 99.00),
    ("Cotton Bedsheet", "Home & Kitchen", 29.99), ("Knife Set", "Home & Kitchen", 54.00),
    ("Yoga Mat", "Sports", 25.00), ("Dumbbell Pair", "Sports", 42.00),
    ("Water Bottle", "Sports", 12.99), ("Python Cookbook", "Books", 31.00),
    ("Data Engineering Handbook", "Books", 44.00),
]


def build_customers(n=60) -> pd.DataFrame:
    rows = []
    for i in range(1, n + 1):
        first, last = random.choice(FIRST), random.choice(LAST)
        city, country = random.choice(LOCATIONS)
        signup = date(2023, 1, 1) + timedelta(days=random.randint(0, 700))
        rows.append({
            "customer_id": f"C{i:03d}",
            "name": f"{first} {last}",
            "email": f"{first}.{last}{i}@example.com",
            "city": city, "country": country,
            "signup_date": signup.isoformat(),
        })
    df = pd.DataFrame(rows)

    # ---- inject dirty data ----
    df.loc[3, "name"] = "  " + df.loc[3, "name"].lower() + " "     # spacing + lower-case
    df.loc[7, "name"] = df.loc[7, "name"].upper()
    df.loc[10, "email"] = df.loc[10, "email"].upper()              # upper-case email
    df.loc[[5, 12, 20], "city"] = None                             # missing city
    df.loc[[8, 30], "email"] = None                                # missing email
    df.loc[15, "country"] = "usa "                                 # inconsistent country
    df.loc[2, "signup_date"] = "03/15/2023"                        # different date format
    df.loc[9, "signup_date"] = "Jun 4, 2023"
    df = pd.concat([df, df.iloc[[1, 6, 18]]], ignore_index=True)   # 3 duplicate customers
    return df


def build_products() -> pd.DataFrame:
    rows = [{"product_id": f"P{i:03d}", "product_name": n, "category": c, "unit_price": f"{p:.2f}"}
            for i, (n, c, p) in enumerate(PRODUCTS, start=1)]
    df = pd.DataFrame(rows)

    # ---- inject dirty data ----
    df.loc[1, "category"] = "electronics"                          # wrong case
    df.loc[2, "category"] = "ELECTRONICS "
    df.loc[7, "category"] = " clothing"
    df.loc[3, "unit_price"] = "$" + df.loc[3, "unit_price"]        # currency symbol
    df.loc[12, "unit_price"] = "$99.00"
    df.loc[16, "unit_price"] = None                                # missing price
    return df


def build_sales(customers: pd.DataFrame, products: pd.DataFrame, n=500) -> pd.DataFrame:
    customer_ids = customers["customer_id"].drop_duplicates().tolist()
    product_prices = {f"P{i:03d}": p for i, (_, _, p) in enumerate(PRODUCTS, start=1)}
    product_ids = list(product_prices)
    # More sales in Nov/Dec to create a realistic seasonal pattern
    month_weights = [6, 6, 7, 7, 8, 8, 8, 9, 9, 10, 14, 16]
    statuses = ["Completed"] * 85 + ["Cancelled"] * 8 + ["Returned"] * 7

    rows = []
    for i in range(1, n + 1):
        month = random.choices(range(1, 13), weights=month_weights)[0]
        d = date(2024, month, random.randint(1, 28))
        pid = random.choice(product_ids)
        rows.append({
            "order_id": f"O{i:04d}",
            "customer_id": random.choice(customer_ids),
            "product_id": pid,
            "order_date": d,
            "quantity": random.choices([1, 2, 3, 4, 5], weights=[50, 25, 12, 8, 5])[0],
            "unit_price": product_prices[pid],
            "discount_pct": random.choice([0, 0, 0, 5, 10, 15, 20]),
            "status": random.choice(statuses),
        })
    df = pd.DataFrame(rows).astype(object)

    # ---- inject dirty data ----
    # Mixed date formats
    def fmt(d):
        r = random.random()
        if r < 0.60: return d.isoformat()                 # 2024-03-05
        if r < 0.85: return d.strftime("%m/%d/%Y")         # 03/05/2024
        return d.strftime("%b %d, %Y")                     # Mar 05, 2024
    df["order_date"] = df["order_date"].apply(fmt)

    idx = df.index.to_list()
    random.shuffle(idx)
    df.loc[idx[0:20], "unit_price"] = None                                     # missing price
    for j in idx[20:45]:
        df.loc[j, "unit_price"] = f"${df.loc[j, 'unit_price']}"                # '$59.99'
    df.loc[idx[45:55], "quantity"] = None                                      # missing quantity
    df.loc[idx[55:100], "discount_pct"] = None                                 # missing discount
    df.loc[idx[100:130], "status"] = df.loc[idx[100:130], "status"].str.lower()  # 'completed'
    df.loc[idx[130:140], "status"] = df.loc[idx[130:140], "status"].str.upper()
    df.loc[idx[140:145], "customer_id"] = df.loc[idx[140:145], "customer_id"].str.lower()
    df.loc[idx[145:148], "product_id"] = "P999"                                # unknown product
    df.loc[idx[148:150], "customer_id"] = None                                 # missing customer
    df = pd.concat([df, df.iloc[idx[150:168]]], ignore_index=True)             # 18 duplicate rows
    return df.sample(frac=1, random_state=1).reset_index(drop=True)            # shuffle


def main() -> None:
    DATA_DIR.mkdir(exist_ok=True)
    customers, products = build_customers(), build_products()
    sales = build_sales(customers, products)
    customers.to_csv(DATA_DIR / "customers.csv", index=False)
    products.to_csv(DATA_DIR / "products.csv", index=False)
    sales.to_csv(DATA_DIR / "sales.csv", index=False)
    print(f"Created customers.csv ({len(customers)}), products.csv ({len(products)}), sales.csv ({len(sales)})")


if __name__ == "__main__":
    main()
