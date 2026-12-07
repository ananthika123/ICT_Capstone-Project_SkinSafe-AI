from services.recommendation_engine import recommend_products

# Sample user skin profile
skin_profile = {
    "skin_type": "dry",
    "concerns": ["dryness", "skin barrier"],
    "sensitive": True,
    "allergies": [],
    "avoid_ingredients": []
}

# Sample analysis output from Member 3
analysis_results = []

# Run recommendation system
recommendations = recommend_products(
    skin_profile=skin_profile,
    analyzed_ingredients=analysis_results,
    top_n=3
)

# Display output
print("\n===== SKINSAFE AI RECOMMENDATIONS =====")

for product in recommendations:
    print("\nProduct:", product["product_name"])
    print("Score:", product["score"])
    print("Reasons:")

    for reason in product["reasons"]:
        print("-", reason)

    print("Warnings:", product["warnings"])