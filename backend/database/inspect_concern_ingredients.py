
import json
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DATABASE_PATH = BASE_DIR / "data" / "matching_ingredients.json"

with open(DATABASE_PATH, "r", encoding="utf-8") as file:
    ingredients = json.load(file)

search_names = [
    "salicylic acid",
    "niacinamide",
    "glycerin",
    "panthenol",
    "ceramide"
]

for search_name in search_names:
    print(f"\n{'=' * 50}")
    print("EXACT SEARCH:", search_name.upper())
    print("=" * 50)

    matches = [
        item for item in ingredients
        if item.get("name", "").strip().lower() == search_name
    ]

    if matches:
        for item in matches:
            print(json.dumps(item, indent=4, ensure_ascii=False))
    else:
        print("No exact ingredient record found.")

print("\nExact inspection completed!")
