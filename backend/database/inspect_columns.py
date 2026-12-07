
import sqlite3
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "data" / "skinsafe.db"

connection = sqlite3.connect(DB_PATH)
cursor = connection.cursor()

tables = ["products", "product_ingredients"]

for table in tables:
    print(f"\n===== {table.upper()} =====")

    cursor.execute(f"PRAGMA table_info({table})")
    columns = cursor.fetchall()

    for column in columns:
        print(column)

    cursor.execute(f"SELECT * FROM {table} LIMIT 3")
    rows = cursor.fetchall()

    print("\nSample records:")
    for row in rows:
        print(row)

connection.close()
