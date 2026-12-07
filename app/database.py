import sqlite3
import json
from app.config import DB_PATH

def init_db():
    """Creates the orders table and seeds sample order records."""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS orders (
            order_id TEXT PRIMARY KEY,
            customer_name TEXT,
            item TEXT,
            amount REAL,
            status TEXT
        )
    """)
    sample_orders = [
        ("ORD101", "Rahul", "Wireless Headphones", 79.99, "Shipped - Arriving Tomorrow"),
        ("ORD102", "Priya", "Smartwatch Pro", 249.00, "Delivered"),
        ("ORD103", "Amit", "USB-C Charging Cable", 19.99, "Processing")
    ]
    cursor.executemany(
        "INSERT OR IGNORE INTO orders VALUES (?, ?, ?, ?, ?)",
        sample_orders
    )
    conn.commit()
    conn.close()

def fetch_order_by_id(order_id: str) -> str:
    """Queries SQLite for real-time order details."""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute(
        "SELECT customer_name, item, amount, status FROM orders WHERE order_id = ?",
        (order_id.strip().upper(),)
    )
    row = cursor.fetchone()
    conn.close()

    if row:
        return json.dumps({
            "found": True,
            "order_id": order_id.upper(),
            "customer_name": row[0],
            "item": row[1],
            "amount": row[2],
            "status": row[3]
        })
    return json.dumps({"found": False, "error": f"Order {order_id} does not exist."})
  
