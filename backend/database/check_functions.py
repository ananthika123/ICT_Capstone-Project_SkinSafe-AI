
import sqlite3
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "data" / "skinsafe.db"

connection = sqlite3.connect(DB_PATH)

query = """
SELECT ingredient_name, function, comedogenic,
       fragrance, eu_allergen, alcohol_type
FROM ingredients
WHERE function IS NOT NULL
  AND function != 'Invalid input / not an ingredient'
LIMIT 25
"""

rows = connection.execute(query).fetchall()

for row in rows:
    print("\nIngredient:", row[0])
    print("Function:", row[1])
    print("Comedogenic:", row[2])
    print("Fragrance:", row[3])
    print("EU allergen:", row[4])
    print("Alcohol type:", row[5])

connection.close()
