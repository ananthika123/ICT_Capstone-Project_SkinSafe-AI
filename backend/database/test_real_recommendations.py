
from services.product_loader import load_products
from services.recommendation_engine import recommend_products

# Load real products from SQLite
products = load_products()

print("Total products loaded:", len(products))

# Test user profile
skin_profile = {
    "skin_type": "oily",
    "concerns": ["acne", "oiliness"],
    "allergies": ["fragrance"],
    "avoid_ingredients": [],
    "sensitive": False
}

# Test recommendation engine
recommendations = recommend_products(
    skin_profile=skin_profile,
    analyzed_ingredients=[],
    products=products,
    top_n=5
)

print("\n===== REAL PRODUCT RECOMMENDATIONS =====")

for product in recommendations:
    print("\nProduct:", product["product_name"])
    print("Brand:", product["brand"])
    print("Score:", product["score"])
    print("Reasons:", product["reasons"])
    print("Warnings:", product["warnings"])
    print("Image:", product["image_url"])
    print("URL:", product["product_url"])

print("\nTotal recommendations:", len(recommendations))
