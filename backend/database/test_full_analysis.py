
import json
from pathlib import Path

from services.ingredient_analysis import analyze_ingredients

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_PATH = BASE_DIR / "data" / "clean_ingredients.json"

with open(DATA_PATH, "r", encoding="utf-8") as file:
    database = json.load(file)

# Sample ingredients (manual OCR simulation)
extracted_ingredients = [
    "Niacinimide",
    "Salicilic acid",
    "Parfum",
    "Glycerol",
    "Hyaluronate",
    "Unknown XYZ ingredient"
]

# Sample user skin profile
skin_profile = {
    "skin_type": "oily",
    "skin_concerns": ["acne", "oiliness"],
    "allergies": ["fragrance"],
    "avoid_list": []
}

results = analyze_ingredients(
    extracted_ingredients,
    database,
    skin_profile
)

for item in results:
    print("\n-----------------------------")
    print("Input:", item["input"])
    print("Matched:", item["matched_name"])
    print("Status:", item["status"])
    print("Confidence:", item["confidence"])
    print("Compatibility:", item["compatibility"])
    print("Allergy conflict:", item["allergy_conflict"])
    print("Manual review:", item["manual_review"])
