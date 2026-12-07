
import sqlite3
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "data" / "skinsafe.db"


def load_products():
    """Load skincare products and their linked ingredients from SQLite."""

    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row

    cursor = connection.cursor()

    cursor.execute("""
        SELECT
            p.code,
            p.product_name,
            p.brands,
            p.categories,
            p.ingredients_text,
            p.url,
            p.image_url,
            p.countries,
            p.search_term
        FROM products p
        ORDER BY p.product_name
    """)

    products = cursor.fetchall()

    results = []

    for product in products:

        cursor.execute("""
            SELECT
                raw_name,
                ingredient_name,
                ingredient_id
            FROM product_ingredients
            WHERE code = ?
            ORDER BY position
        """, (product["code"],))

        ingredient_rows = cursor.fetchall()

        ingredients = [
            {
                "raw_name": row["raw_name"],
                "ingredient_name": row["ingredient_name"],
                "ingredient_id": row["ingredient_id"]
            }
            for row in ingredient_rows
        ]

        results.append({
            "id": product["code"],
            "name": product["product_name"],
            "brand": product["brands"],
            "category": product["categories"],
            "ingredients": ingredients,
            "ingredients_text": product["ingredients_text"],
            "url": product["url"],
            "image_url": product["image_url"],
            "countries": product["countries"],
            "search_term": product["search_term"]
        })

    connection.close()

    return results
