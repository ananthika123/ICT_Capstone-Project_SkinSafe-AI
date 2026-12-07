
from services.product_loader import load_products
from services.recommendation_engine import normalize

products = load_products()

fragrance_terms = {
    "fragrance",
    "parfum",
    "perfume",
    "aroma"
}

print("===== FRAGRANCE DETECTION TEST =====")

total_with_fragrance = 0

for product in products:

    ingredients = {
        normalize(item.get("ingredient_name"))
        for item in product.get("ingredients", [])
        if item.get("ingredient_name")
    }

    matches = ingredients & fragrance_terms

    if matches:
        total_with_fragrance += 1

        print("\nProduct:", product["name"])
        print("Brand:", product["brand"])
        print("Detected:", sorted(matches))

print("\nProducts with detected fragrance terms:",
      total_with_fragrance)
