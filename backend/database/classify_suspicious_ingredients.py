import csv
from pathlib import Path

input_file = Path("data/suspicious_ingredient_review.csv")
output_file = Path("data/classified_ingredient_review.csv")

packaging_phrases = [
    "directions",
    "warnings",
    "keep out of reach",
    "external use only",
    "consult a doctor",
    "apply liberally",
    "reapply",
    "sun exposure",
    "poison control",
    "questions or comments",
    "www.",
    "http",
    "other information",
    "made in",
    "call toll",
    "phone",
    "satisfaction guaranteed",
    "ingredients from organic farming",
]

with input_file.open("r", encoding="utf-8-sig", newline="") as file:
    rows = list(csv.DictReader(file))

for row in rows:
    ingredient = row["ingredient"].lower()
    reasons = row["reasons"].lower()

    if any(phrase in ingredient for phrase in packaging_phrases):
        classification = "PACKAGING_TEXT"

    elif len(ingredient.split()) <= 2 and len(ingredient) <= 25:
        classification = "MANUAL_REVIEW"

    elif "long entry" in reasons or len(ingredient.split()) > 5:
        classification = "POSSIBLE_INGREDIENT_LIST"

    else:
        classification = "MANUAL_REVIEW"

    row["suggested_classification"] = classification
    row["review_required"] = "YES"

fieldnames = list(rows[0].keys())

with output_file.open("w", encoding="utf-8-sig", newline="") as file:
    writer = csv.DictWriter(file, fieldnames=fieldnames)
    writer.writeheader()
    writer.writerows(rows)

print("Classification completed!")
print("Total records:", len(rows))

for category in [
    "PACKAGING_TEXT",
    "POSSIBLE_INGREDIENT_LIST",
    "MANUAL_REVIEW",
]:
    count = sum(
        row["suggested_classification"] == category
        for row in rows
    )
    print(f"{category}: {count}")

print("Saved to:", output_file)