
from services.product_loader import load_products
from services.recommendation_engine import (
    get_product_ingredients,
    find_allergy_conflicts
)

products = load_products()

test_allergies = [
    "fragrance",
    "limonene",
    "linalool",
    "citronellol"
]

print("===== ALLERGY FILTER VALIDATION =====")
print("Total products:", len(products))

for allergy in test_allergies:

    matched_products = []

    for product in products:

        ingredients = get_product_ingredients(product)

        conflicts = find_allergy_conflicts(
            ingredients,
            {allergy}
        )

        if conflicts:
            matched_products.append({
                "name": product.get("name"),
                "ingredients": sorted(conflicts)
            })

    print("\nAllergy:", allergy)
    print("Products containing matching ingredients:",
          len(matched_products))

    for product in matched_products[:5]:
        print(
            "-",
            product["name"],
            "| Matched:",
            ", ".join(product["ingredients"])
        )

print("\nValidation completed!")
