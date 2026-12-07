
import sqlite3
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "data" / "skinsafe.db"

connection = sqlite3.connect(DB_PATH)

total = connection.execute(
    "SELECT COUNT(*) FROM ingredients"
).fetchone()[0]

valid_looking = connection.execute("""
    SELECT COUNT(*)
    FROM ingredients
    WHERE ingredient_name NOT LIKE '%:%'
    AND ingredient_name NOT LIKE '%{%'
""").fetchone()[0]

print("Total ingredients:", total)
print("Valid-looking names:", valid_looking)
print("Names needing further inspection:", total - valid_looking)


print("\nRecords needing inspection:")

rows = connection.execute("""
    SELECT ingredient_id, ingredient_name, function
    FROM ingredients
    WHERE ingredient_name LIKE '%:%'
       OR ingredient_name LIKE '%{%'
    ORDER BY ingredient_id
""").fetchall()

for row in rows:
    print(
        row[0],
        repr(row[1]),
        "| Function:",
        repr(row[2])
    )

connection.close()
