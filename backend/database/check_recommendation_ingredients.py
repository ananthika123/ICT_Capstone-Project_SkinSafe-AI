
import sqlite3
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "data" / "skinsafe.db"

ingredient_names = [
    "salicylic acid",
    "niacinamide",
    "glycerin",
    "panthenol"
]

connection = sqlite3.connect(DB_PATH)
cursor = connection.cursor()

for name in ingredient_names:
    print(f"\n{'=' * 50}")
    print("INGREDIENT:", name.upper())
    print("=" * 50)

    cursor.execute("""
        SELECT
            i.ingredient_id,
            i.ingredient_name,
            COUNT(DISTINCT pi.code) AS product_count
        FROM ingredients i
        LEFT JOIN product_ingredients pi
            ON i.ingredient_id = pi.ingredient_id
        WHERE LOWER(TRIM(i.ingredient_name)) = ?
        GROUP BY i.ingredient_id, i.ingredient_name
    """, (name,))

    results = cursor.fetchall()

    if results:
        for row in results:
            print(
                "ID:", row[0],
                "| Name:", row[1],
                "| Products:", row[2]
            )
    else:
        print("No exact SQLite ingredient record found.")

connection.close()

print("\nCheck completed!")
