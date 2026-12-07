
import json
from pathlib import Path
from collections import Counter

from services.product_loader import load_products
from database.clean_product_categories import normalize_category


# ==========================================
# LOAD PRODUCTS
# ==========================================

products = load_products()


# ==========================================
# NORMALIZE PRODUCT CATEGORIES
# ==========================================

for product in products:

    product["normalized_category"] = normalize_category(
        category=product.get("category"),
        product_name=product.get("name"),
        search_term=product.get("search_term")
    )


# ==========================================
# CATEGORY COUNTS
# ==========================================

category_counts = Counter(
    product["normalized_category"]
    for product in products
)


# ==========================================
# OUTPUT FILE PATH
# ==========================================

OUTPUT_PATH = (
    Path(__file__).resolve().parent.parent
    / "data"
    / "clean_products.json"
)


# ==========================================
# EXPORT CLEAN PRODUCT DATABASE
# ==========================================

with open(OUTPUT_PATH, "w", encoding="utf-8") as file:

    json.dump(
        products,
        file,
        indent=4,
        ensure_ascii=False
    )


# ==========================================
# DISPLAY EXPORT RESULTS
# ==========================================

print("\n===== PRODUCT DATABASE EXPORT =====")

print("Total products:", len(products))

print("\n===== CATEGORY DISTRIBUTION =====")

for category, count in category_counts.most_common():

    print(f"{category}: {count}")


# ==========================================
# VERIFY EYE CREAM
# ==========================================

print("\n===== EYE CREAM VERIFICATION =====")

for product in products:

    if product["normalized_category"] == "Eye Cream":

        print("Product:", product.get("name"))
        print("Category:", product["normalized_category"])


# ==========================================
# COMPLETION
# ==========================================

print("\nClean product database exported successfully!")
print("Saved location:", OUTPUT_PATH)
