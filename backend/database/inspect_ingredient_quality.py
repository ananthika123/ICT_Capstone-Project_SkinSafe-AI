
import json
from pathlib import Path
from collections import Counter


# ==========================================
# FILE PATHS
# ==========================================

BASE_DIR = Path(__file__).resolve().parent.parent

PRODUCT_PATH = BASE_DIR / "data" / "clean_products.json"


# ==========================================
# LOAD PRODUCTS
# ==========================================

with open(PRODUCT_PATH, "r", encoding="utf-8") as file:
    products = json.load(file)


# ==========================================
# QUALITY COUNTERS
# ==========================================

total_ingredients = 0
missing_ids = 0
empty_names = 0
duplicate_names = 0

ingredient_frequency = Counter()
missing_id_examples = []
suspicious_names = []


# ==========================================
# INSPECT EACH PRODUCT
# ==========================================

for product in products:

    seen_in_product = set()

    for ingredient in product.get("ingredients", []):

        total_ingredients += 1

        name = str(
            ingredient.get("ingredient_name") or ""
        ).strip().lower()

        ingredient_id = ingredient.get("ingredient_id")

        # Empty names
        if not name:
            empty_names += 1
            continue

        ingredient_frequency[name] += 1

        # Missing ingredient IDs
        if ingredient_id is None:

            missing_ids += 1

            if len(missing_id_examples) < 20:
                missing_id_examples.append({
                    "product": product.get("name"),
                    "ingredient": name
                })

        # Duplicate ingredients in the same product
        if name in seen_in_product:
            duplicate_names += 1

        seen_in_product.add(name)

        # Potentially suspicious names
        if (
            len(name) < 2
            or len(name) > 100
            or any(char.isdigit() for char in name)
            and len(name) < 5
        ):

            if len(suspicious_names) < 30:
                suspicious_names.append({
                    "product": product.get("name"),
                    "ingredient": name
                })


# ==========================================
# DISPLAY RESULTS
# ==========================================

print("\n===== INGREDIENT QUALITY REPORT =====")

print("Total products:", len(products))
print("Total ingredient entries:", total_ingredients)

print("\n===== DATA QUALITY =====")

print("Missing ingredient IDs:", missing_ids)
print("Empty ingredient names:", empty_names)
print("Duplicate names within products:", duplicate_names)
print("Unique ingredient names:", len(ingredient_frequency))


# ==========================================
# MISSING ID EXAMPLES
# ==========================================

print("\n===== MISSING ID EXAMPLES =====")

for item in missing_id_examples:

    print("Product:", item["product"])
    print("Ingredient:", item["ingredient"])
    print("-" * 40)


# ==========================================
# SUSPICIOUS NAME EXAMPLES
# ==========================================

print("\n===== SUSPICIOUS NAME EXAMPLES =====")

for item in suspicious_names:

    print("Product:", item["product"])
    print("Ingredient:", item["ingredient"])
    print("-" * 40)


# ==========================================
# MOST COMMON INGREDIENTS
# ==========================================

print("\n===== TOP 20 INGREDIENTS =====")

for name, count in ingredient_frequency.most_common(20):

    print(f"{name}: {count}")


print("\nInspection completed!")
