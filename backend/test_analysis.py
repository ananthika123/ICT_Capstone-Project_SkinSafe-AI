
import json
from pathlib import Path

from services.ingredient_analysis import analyze_ingredients


# Load temporary ingredient database
database_path = Path("data/ingredients.json")

with open(database_path, "r", encoding="utf-8") as file:
    database = json.load(file)


# Sample user skin profile
skin_profile = {
    "skin_type": "oily",
    "skin_concerns": ["acne", "sensitivity"],
    "allergies": ["fragrance"],
    "avoid_list": ["alcohol"]
}


# Simulated OCR output
ocr_ingredients = [
    "Niacinimide",
    "Salicilic acid",
    "Parfum",
    "Glycerol",
    "Unknown XYZ ingredient"
]


# Run the complete ingredient analysis
results = analyze_ingredients(
    ocr_ingredients,
    database,
    skin_profile
)


# Display results
for result in results:

    print("\n" + "=" * 50)

    print("OCR Input:", result["input"])
    print("Matched Ingredient:", result["matched_name"])
    print("Confidence:", result["confidence"])
    print("Status:", result["status"])
    print("Functions:", result["functions"])
    print("Concerns:", result["concerns"])
    print("Compatibility:", result["compatibility"])
    print("Allergy Conflict:", result["allergy_conflict"])
    print("Avoid-list Conflict:", result["avoid_list_conflict"])
    print("Manual Review:", result["manual_review"])

    if result.get("personalized_notes"):
        print("Personalized Notes:", result["personalized_notes"])
