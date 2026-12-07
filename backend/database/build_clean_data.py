import json
import re
from pathlib import Path

from .db_loader import load_ingredient_database


BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"

METADATA_PATTERNS = [
    r'^\s*"?alt"\s*:',
    r'^\s*"?category\s+l\d+"\s*:',
    r'^\s*"?condition"\s*:',
    r'^\s*"?featuredmedia"\s*:',
    r'^\s*"?handle"\s*:',
    r'^\s*"?mpn"\s*:',
    r'^\s*"?name"\s*:',
    r'^\s*"?subcategory',
    r'^basename\s*:',
    r'^brandname\s*:',
    r'^l3categoryname\s*:',
    r'^optiondisplayname\s*:'
]


def is_metadata(name):
    name = name.strip().lower()

    return any(
        re.search(pattern, name)
        for pattern in METADATA_PATTERNS
    )


def build_clean_dataset():

    database = load_ingredient_database()

    clean_ingredients = []
    excluded_ingredients = []

    for ingredient in database:

        if is_metadata(ingredient["name"]):
            excluded_ingredients.append(ingredient)
        else:
            clean_ingredients.append(ingredient)

    clean_path = DATA_DIR / "clean_ingredients.json"
    excluded_path = DATA_DIR / "excluded_ingredients.json"

    with open(clean_path, "w", encoding="utf-8") as file:
        json.dump(
            clean_ingredients,
            file,
            indent=4,
            ensure_ascii=False
        )

    with open(excluded_path, "w", encoding="utf-8") as file:
        json.dump(
            excluded_ingredients,
            file,
            indent=4,
            ensure_ascii=False
        )

    print("Dataset preparation completed!")
    print("Original records:", len(database))
    print("Clean candidate records:", len(clean_ingredients))
    print("Excluded metadata records:", len(excluded_ingredients))

    print("\nFiles created:")
    print(clean_path)
    print(excluded_path)


if __name__ == "__main__":
    build_clean_dataset()