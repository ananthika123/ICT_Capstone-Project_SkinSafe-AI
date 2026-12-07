
import sqlite3
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "data" / "skinsafe.db"

connection = sqlite3.connect(DB_PATH)
cursor = connection.cursor()

print("\n===== PRODUCT DATABASE QUALITY =====")

# Total products
cursor.execute("SELECT COUNT(*) FROM products")
print("Total products:", cursor.fetchone()[0])

# Products with ingredient text
cursor.execute("""
    SELECT COUNT(*)
    FROM products
    WHERE ingredients_text IS NOT NULL
    AND TRIM(ingredients_text) != ''
""")
print("Products with ingredient text:", cursor.fetchone()[0])

# Products with linked ingredient records
cursor.execute("""
    SELECT COUNT(DISTINCT p.code)
    FROM products p
    INNER JOIN product_ingredients pi
    ON p.code = pi.code
""")
print("Products with linked ingredients:", cursor.fetchone()[0])

# Products without linked ingredient records
cursor.execute("""
    SELECT COUNT(*)
    FROM products p
    WHERE NOT EXISTS (
        SELECT 1
        FROM product_ingredients pi
        WHERE pi.code = p.code
    )
""")
print("Products without linked ingredients:", cursor.fetchone()[0])

# Duplicate product codes
cursor.execute("""
    SELECT COUNT(*)
    FROM (
        SELECT code
        FROM products
        GROUP BY code
        HAVING COUNT(*) > 1
    )
""")
print("Duplicate product codes:", cursor.fetchone()[0])

# Products from India
cursor.execute("""
    SELECT COUNT(*)
    FROM products
    WHERE LOWER(countries) LIKE '%india%'
""")
print("Products from India:", cursor.fetchone()[0])

# Missing ingredient names
cursor.execute("""
    SELECT COUNT(*)
    FROM product_ingredients
    WHERE ingredient_name IS NULL
    OR TRIM(ingredient_name) = ''
""")
print("Missing ingredient names:", cursor.fetchone()[0])

connection.close()

print("\nQuality inspection completed!")
