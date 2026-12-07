
import json
from pathlib import Path

from services.ingredient_matcher import (
    match_ingredient,
    build_ingredient_index
)

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_PATH = BASE_DIR / "data" / "matching_ingredients.json"

with open(DATA_PATH, "r", encoding="utf-8") as file:
    database = json.load(file)

test_ingredients = [
    "Niacinimide",
    "Salicilic acid",
    "Parfum",
    "Glycerol",
    "Hyaluronate",
    "Unknown XYZ ingredient"
]

print("Total ingredients loaded:", len(database))

# Build index only once
ingredient_index = build_ingredient_index(database)

print("Total lookup terms:", len(ingredient_index))

for name in test_ingredients:

    result = match_ingredient(name, index=ingredient_index)

    matched = result["matched"]

    print("\nInput:", name)
    print("Matched:", matched["name"] if matched else None)
    print("Confidence:", result["confidence"])
    print("Status:", result["status"])
