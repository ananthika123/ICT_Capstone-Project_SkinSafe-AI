
from services.product_loader import load_products

products = load_products()

test_allergies = [
    "limonene",
    "linalool",
    "citronellol",
    "benzyl salicylate",
    "geraniol"
]

print("===== INDIVIDUAL ALLERGY TEST =====")

for allergy in test_allergies:

    matching_products = []

    for product in products:

        ingredients = {
            item["ingredient_name"].lower().strip()
            for item in product["ingredients"]
            if item.get("ingredient_name")
        }

        if allergy in ingredients:
            matching_products.append(product)

    print(f"\nAllergy: {allergy}")
    print("Matching products:", len(matching_products))

    for product in matching_products[:3]:
        print(
            "-",
            product["name"],
            "| Brand:",
            product["brand"]
        )

print("\nAllergy test completed!")
