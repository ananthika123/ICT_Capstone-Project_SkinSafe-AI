
import sqlite3
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "data" / "skinsafe.db"

connection = sqlite3.connect(DB_PATH)
cursor = connection.cursor()

queries = {
    "Fragrance flag = 1": """
        SELECT COUNT(*) FROM ingredients
        WHERE fragrance = 1
    """,

    "EU allergen flag = 1": """
        SELECT COUNT(*) FROM ingredients
        WHERE eu_allergen = 1
    """,

    "Both flags = 1": """
        SELECT COUNT(*) FROM ingredients
        WHERE fragrance = 1 AND eu_allergen = 1
    """,

    "Fragrance flag = 1 but EU allergen = 0": """
        SELECT COUNT(*) FROM ingredients
        WHERE fragrance = 1 AND eu_allergen = 0
    """,

    "EU allergen flag = 1 but fragrance = 0": """
        SELECT COUNT(*) FROM ingredients
        WHERE eu_allergen = 1 AND fragrance = 0
    """
}

print("===== FRAGRANCE FLAG SUMMARY =====")

for label, query in queries.items():
    cursor.execute(query)
    print(label + ":", cursor.fetchone()[0])

connection.close()
