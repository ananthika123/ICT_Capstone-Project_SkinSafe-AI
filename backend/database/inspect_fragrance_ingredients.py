
import sqlite3
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "data" / "skinsafe.db"

connection = sqlite3.connect(DB_PATH)
cursor = connection.cursor()

cursor.execute("""
    SELECT ingredient_id, ingredient_name, fragrance, eu_allergen
    FROM ingredients
    WHERE LOWER(ingredient_name) LIKE '%fragrance%'
       OR LOWER(ingredient_name) LIKE '%parfum%'
       OR LOWER(ingredient_name) LIKE '%linalool%'
       OR LOWER(ingredient_name) LIKE '%limonene%'
       OR LOWER(ingredient_name) LIKE '%citronellol%'
    ORDER BY ingredient_name
    LIMIT 50
""")

rows = cursor.fetchall()

print("===== FRAGRANCE-RELATED INGREDIENTS =====")

for row in rows:
    print(row)

print("\nTotal records displayed:", len(rows))

connection.close()
