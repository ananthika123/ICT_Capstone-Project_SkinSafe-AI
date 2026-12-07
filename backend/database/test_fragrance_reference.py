
import json
from pathlib import Path

from services.product_loader import load_products

BASE_DIR = Path(__file__).resolve().parent.parent
REFERENCE_PATH = BASE_DIR / "data" / "fragrance_reference.json"

with open(REFERENCE_PATH, "r", encoding="utf-8") as file:
    reference = json.load(file)

products = load_products()

general_terms = set(reference["general_fragrance_declarations"])
allergen_terms = set(reference["fragrance_allergen_candidates"])
essential_oils = set(reference["essential_oils_for_review"])

general_matches = 0
allergen_matches = 0
essential_oil_matches = 0

print("===== FRAGRANCE REFERENCE TEST =====")

for product in products:

    ingredients = {
        item["ingredient_name"].lower().strip()
        for item in product["ingredients"]
        if item.get("ingredient_name")
    }

    general_found = ingredients & general_terms
    allergens_found = ingredients & allergen_terms
    oils_found = ingredients & essential_oils

    if general_found:
        general_matches += 1

    if allergens_found:
        allergen_matches += 1

    if oils_found:
        essential_oil_matches += 1

print("\nTotal products:", len(products))
print("Products with general fragrance terms:", general_matches)
print("Products with allergen candidate names:", allergen_matches)
print("Products with essential oil names:", essential_oil_matches)

print("\nReference test completed!")
