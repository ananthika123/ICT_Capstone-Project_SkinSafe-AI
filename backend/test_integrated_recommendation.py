import json
from pathlib import Path

from services.ingredient_analysis import analyze_ingredients
from services.recommendation_engine import recommend_products


# ==========================================
# 1. LOAD INGREDIENT DATABASE
# ==========================================

database_path = Path("data/ingredients.json")

with open(database_path, "r", encoding="utf-8") as file:
    database = json.load(file)


# ==========================================
# 2. USER SKIN PROFILE
# ==========================================

skin_profile = {
    "skin_type": "oily",

    # Used by Member 3's ingredient analysis
    "skin_concerns": ["acne", "sensitivity"],
    "avoid_list": ["alcohol"],

    # Used by Member 4's recommendation engine
    "concerns": ["acne", "sensitivity"],
    "avoid_ingredients": ["alcohol"],

    "allergies": ["fragrance"],
    "sensitive": True
}


# ==========================================
# 3. SIMULATED OCR INGREDIENTS
# ==========================================

ocr_ingredients = [
    "Niacinimide",
    "Salicilic acid",
    "Parfum",
    "Glycerol",
    "Unknown XYZ ingredient"
]


# ==========================================
# 4. INGREDIENT ANALYSIS
# ==========================================

analysis_results = analyze_ingredients(
    ocr_ingredients,
    database,
    skin_profile
)


# ==========================================
# 5. PRODUCT RECOMMENDATIONS
# ==========================================

recommendations = recommend_products(
    skin_profile=skin_profile,
    analyzed_ingredients=analysis_results,
    top_n=3
)


# ==========================================
# 6. DISPLAY INGREDIENT ANALYSIS
# ==========================================

print("\n" + "=" * 60)
print("         SKINSAFE AI INGREDIENT ANALYSIS")
print("=" * 60)

for result in analysis_results:

    print("\nIngredient:", result["input"])
    print("Matched:", result["matched_name"])
    print("Status:", result["status"])
    print("Compatibility:", result["compatibility"])
    print("Allergy Conflict:", result["allergy_conflict"])
    print("Avoid-list Conflict:", result["avoid_list_conflict"])


# ==========================================
# 7. DISPLAY RECOMMENDATIONS
# ==========================================

print("\n" + "=" * 60)
print("         PERSONALIZED PRODUCT RECOMMENDATIONS")
print("=" * 60)

if not recommendations:
    print("No suitable products found.")

else:
    for product in recommendations:

        print("\nProduct:", product["product_name"])
        print("Score:", product["score"])

        print("Reasons:")
        for reason in product["reasons"]:
            print("-", reason)

        print("Warnings:", product["warnings"])


print("\nIntegration test completed!")