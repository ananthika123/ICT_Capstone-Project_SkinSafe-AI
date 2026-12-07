import sqlite3
from pathlib import Path


# Locate the SQLite database
BASE_DIR = Path(__file__).resolve().parent.parent
DATABASE_PATH = BASE_DIR / "data" / "skinsafe.db"


def load_ingredient_database():
    """
    Load ingredients and their synonyms from SQLite.

    Convert database records into the dictionary format
    expected by Member 3's existing analysis services.
    """

    if not DATABASE_PATH.exists():
        raise FileNotFoundError(
            f"Database not found: {DATABASE_PATH}"
        )

    connection = sqlite3.connect(DATABASE_PATH)
    connection.row_factory = sqlite3.Row

    try:
        cursor = connection.cursor()

        cursor.execute("""
            SELECT
                i.ingredient_id,
                i.ingredient_name,
                i.function,
                s.synonym
            FROM ingredients i
            LEFT JOIN synonyms s
                ON i.ingredient_id = s.ingredient_id
            ORDER BY i.ingredient_id
        """)

        rows = cursor.fetchall()

        ingredient_database = {}

        for row in rows:
            ingredient_id = row["ingredient_id"]

            if ingredient_id not in ingredient_database:
                function = row["function"]

                ingredient_database[ingredient_id] = {
                    "ingredient_id": ingredient_id,
                    "name": row["ingredient_name"].strip(),
                    "aliases": [],
                    "functions": (
                        [function.strip()]
                        if function and function.strip()
                        else []
                    ),
                    "concerns": [],
                    "skin_types": [],
                    "avoid_tags": []
                }

            synonym = row["synonym"]

            if synonym:
                synonym = synonym.strip()

                if synonym and synonym.lower() != (
                    ingredient_database[ingredient_id]["name"].lower()
                ):
                    ingredient_database[ingredient_id]["aliases"].append(
                        synonym
                    )

        return list(ingredient_database.values())

    finally:
        connection.close()


# Test database loading
if __name__ == "__main__":

    database = load_ingredient_database()

    print("Database loaded successfully!")
    print("Total ingredients:", len(database))

    print("\nSample ingredient:")
    if database:
        print(database[0])