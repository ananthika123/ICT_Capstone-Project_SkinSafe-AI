
import csv
from pathlib import Path

INPUT_FILE = Path("data/refined_ingredient_review.csv")
OUTPUT_FILE = Path("data/manual_ingredient_review.csv")

NEW_COLUMNS = [
    "verified_ingredients",
    "excluded_packaging_text",
    "corrected_classification",
    "verification_status",
    "review_notes",
]

if not INPUT_FILE.exists():
    raise FileNotFoundError(f"Input file not found: {INPUT_FILE}")

with INPUT_FILE.open("r", encoding="utf-8-sig", newline="") as file:
    reader = csv.DictReader(file)
    rows = list(reader)
    original_columns = reader.fieldnames

if not original_columns:
    raise ValueError("Input CSV has no column headers.")

for row in rows:
    for column in NEW_COLUMNS:
        row[column] = ""

output_columns = list(original_columns)

for column in NEW_COLUMNS:
    if column not in output_columns:
        output_columns.append(column)

with OUTPUT_FILE.open("w", encoding="utf-8-sig", newline="") as file:
    writer = csv.DictWriter(file, fieldnames=output_columns)
    writer.writeheader()
    writer.writerows(rows)

print("\n===== MANUAL REVIEW FILE CREATED =====")
print(f"Total records: {len(rows)}")
print(f"New columns added: {len(NEW_COLUMNS)}")
print(f"Output: {OUTPUT_FILE}")
print("Original files were not modified.")
