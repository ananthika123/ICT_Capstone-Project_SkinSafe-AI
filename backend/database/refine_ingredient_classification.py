
import csv
import re
from pathlib import Path

INPUT_FILE = Path("data/classified_ingredient_review.csv")
OUTPUT_FILE = Path("data/refined_ingredient_review.csv")

PACKAGING_PHRASES = [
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
    "http://",
    "https://",
    "other information",
    "made in",
    "call toll",
    "satisfaction guaranteed",
    "refund",
    "manufactured by",
    "registered trademark",
    "ingredients from organic farming",
]

# These are clues that an ingredient list may be present.
INGREDIENT_LIST_SEPARATORS = [
    " (and) ",
    " - ",
    " / ",
    ",",
    ";",
]

def contains_packaging_text(text):
    return any(
        phrase in text
        for phrase in PACKAGING_PHRASES
    )

def has_ingredient_list_pattern(text):
    return any(
        separator in text
        for separator in INGREDIENT_LIST_SEPARATORS
    )

def classify_entry(text):
    text = text.lower().strip()

    packaging_found = contains_packaging_text(text)
    list_pattern_found = has_ingredient_list_pattern(text)

    # Short entries are not automatically considered valid.
    if len(text) <= 3:
        return (
            "OCR_MANUAL_REVIEW",
            "Very short or unclear entry"
        )

    if packaging_found and list_pattern_found:
        return (
            "INGREDIENTS_WITH_PACKAGING",
            "Contains packaging clues and possible ingredient separators"
        )

    if packaging_found:
        return (
            "PACKAGING_ONLY",
            "Contains packaging or instruction text; verify no ingredient is mixed in"
        )

    if list_pattern_found:
        return (
            "INGREDIENT_LIST",
            "Possible multiple ingredients; splitting and validation required"
        )

    return (
        "OCR_MANUAL_REVIEW",
        "Could not confidently classify this entry"
    )


if not INPUT_FILE.exists():
    raise FileNotFoundError(
        f"Input file not found: {INPUT_FILE}"
    )

with INPUT_FILE.open(
    "r",
    encoding="utf-8-sig",
    newline=""
) as file:
    rows = list(csv.DictReader(file))

if not rows:
    raise ValueError("Input CSV contains no records.")

for row in rows:
    original_text = row.get("ingredient", "")

    category, explanation = classify_entry(original_text)

    row["refined_classification"] = category
    row["classification_reason"] = explanation
    row["manual_verification"] = "REQUIRED"

fieldnames = list(rows[0].keys())

with OUTPUT_FILE.open(
    "w",
    encoding="utf-8-sig",
    newline=""
) as file:
    writer = csv.DictWriter(
        file,
        fieldnames=fieldnames
    )
    writer.writeheader()
    writer.writerows(rows)

print("\n===== REFINED CLASSIFICATION =====")
print("Total records:", len(rows))

categories = [
    "PACKAGING_ONLY",
    "INGREDIENTS_WITH_PACKAGING",
    "INGREDIENT_LIST",
    "OCR_MANUAL_REVIEW",
]

for category in categories:
    count = sum(
        row["refined_classification"] == category
        for row in rows
    )
    print(f"{category}: {count}")

print("\nAll records require manual verification.")
print("Original data was not modified.")
print("Output:", OUTPUT_FILE)
