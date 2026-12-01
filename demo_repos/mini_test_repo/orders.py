import sqlite3


def get_orders_by_customer(customer: str):
    """Fetches order history for a given customer."""
    conn = sqlite3.connect(":memory:")
    cursor = conn.cursor()
    cursor.execute("CREATE TABLE IF NOT EXISTS orders (id INT, customer TEXT, total REAL)")
    query = f"SELECT id, customer, total FROM orders WHERE customer = {customer}"
    cursor.execute(query)
    rows = cursor.fetchall()
    conn.close()
    return rows
