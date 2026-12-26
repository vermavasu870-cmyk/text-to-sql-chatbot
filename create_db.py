"""
create_db.py
Sample sales database (SQLite) banata hai: customers, products, orders.
Run:  python create_db.py
Agar tumhare paas Kaggle ka CSV hai toh bhi use kar sakte ho (neeche comment dekho).
"""
import random
import sqlite3
from datetime import date, timedelta

random.seed(42)  # har baar same data aaye

DB_PATH = "sales.db"

CITIES = ["Jammu", "Delhi", "Mumbai", "Chandigarh", "Pune", "Bengaluru", "Kolkata", "Jaipur"]
FIRST = ["Aarav", "Vivaan", "Aditya", "Riya", "Ananya", "Priya", "Rohan", "Kabir", "Simran", "Neha",
         "Arjun", "Isha", "Manav", "Tanvi", "Karan", "Sneha", "Harsh", "Pooja", "Dev", "Meera"]
LAST = ["Sharma", "Verma", "Gupta", "Singh", "Kour", "Mehta", "Khan", "Patel", "Reddy", "Das"]

PRODUCTS = [
    ("Laptop", "Electronics", 55000), ("Smartphone", "Electronics", 22000),
    ("Headphones", "Electronics", 2500), ("Smart Watch", "Electronics", 6000),
    ("Keyboard", "Accessories", 1200), ("Mouse", "Accessories", 600),
    ("Backpack", "Accessories", 1800), ("Water Bottle", "Home", 400),
    ("Desk Lamp", "Home", 900), ("Office Chair", "Home", 7500),
    ("Notebook Pack", "Stationery", 250), ("Pen Set", "Stationery", 150),
    ("T-Shirt", "Clothing", 700), ("Jeans", "Clothing", 1800), ("Sneakers", "Clothing", 3200),
]


def main():
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()

    cur.executescript("""
        DROP TABLE IF EXISTS orders;
        DROP TABLE IF EXISTS products;
        DROP TABLE IF EXISTS customers;

        CREATE TABLE customers (
            customer_id INTEGER PRIMARY KEY,
            name        TEXT,
            city        TEXT,
            signup_date TEXT
        );
        CREATE TABLE products (
            product_id INTEGER PRIMARY KEY,
            name       TEXT,
            category   TEXT,
            price      REAL
        );
        CREATE TABLE orders (
            order_id    INTEGER PRIMARY KEY,
            customer_id INTEGER,
            product_id  INTEGER,
            quantity    INTEGER,
            order_date  TEXT,
            amount      REAL,
            FOREIGN KEY (customer_id) REFERENCES customers(customer_id),
            FOREIGN KEY (product_id)  REFERENCES products(product_id)
        );
    """)

    # customers
    start = date(2023, 1, 1)
    customers = []
    for cid in range(1, 201):
        name = f"{random.choice(FIRST)} {random.choice(LAST)}"
        signup = start + timedelta(days=random.randint(0, 700))
        customers.append((cid, name, random.choice(CITIES), signup.isoformat()))
    cur.executemany("INSERT INTO customers VALUES (?,?,?,?)", customers)

    # products
    cur.executemany(
        "INSERT INTO products VALUES (?,?,?,?)",
        [(i + 1, n, c, p) for i, (n, c, p) in enumerate(PRODUCTS)],
    )

    # orders (2023-01-01 se 2025-12-31 ke beech)
    orders = []
    end = date(2025, 12, 31)
    span = (end - start).days
    for oid in range(1, 2501):
        cust = random.randint(1, 200)
        pid = random.randint(1, len(PRODUCTS))
        qty = random.randint(1, 4)
        d = start + timedelta(days=random.randint(0, span))
        amount = PRODUCTS[pid - 1][2] * qty
        orders.append((oid, cust, pid, qty, d.isoformat(), amount))
    cur.executemany("INSERT INTO orders VALUES (?,?,?,?,?,?)", orders)

    conn.commit()
    conn.close()
    print(f"Done! {DB_PATH} ban gaya: 200 customers, {len(PRODUCTS)} products, 2500 orders.")

    # --- Kaggle CSV use karna ho toh (optional) ---
    # import pandas as pd
    # df = pd.read_csv("data/sales.csv")
    # conn = sqlite3.connect(DB_PATH)
    # df.to_sql("sales", conn, if_exists="replace", index=False)


if __name__ == "__main__":
    main()
