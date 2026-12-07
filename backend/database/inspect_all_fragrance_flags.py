
import sqlite3
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "data" / "skinsafe.db"

connection = sqlite3.connect(DB_PATH)
cursor = connection.cursor()

cursor.execute("""
    SELECT
        ingredient_id,
        ingredient_name,
        fragrance,
        eu_allergen
    FROM ingredients
    WHERE fragrance = 1
    ORDER BY ingredient_name
""")

rows = cursor.fetchall()

print("===== ALL FRAGRANCE-FLAGGED INGREDIENTS =====")

for row in rows:
    print(row)

print("\nTotal records:", len(rows))

connection.close()
