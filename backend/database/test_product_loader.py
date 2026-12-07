
from services.product_loader import load_products


products = load_products()

print("Total products loaded:", len(products))

print("\nFirst product:")
print(products[0]["name"])
print("Brand:", products[0]["brand"])
print("Ingredient count:", len(products[0]["ingredients"]))

print("\nFirst five ingredients:")

for ingredient in products[0]["ingredients"][:5]:
    print(
        ingredient["raw_name"],
        "->",
        ingredient["ingredient_name"]
    )
from collections import Counter

category_counts = Counter(
    product.get("category")
    for product in load_products()
)

print("\n===== PRODUCT CATEGORIES =====")

for category, count in category_counts.most_common():
    print(category, ":", count)