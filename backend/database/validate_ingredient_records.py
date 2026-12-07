
import sqlite3
import json
import re
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

DB_PATH = BASE_DIR / "data" / "skinsafe.db"
OUTPUT_DIR = BASE_DIR / "data"

METADATA_PATTERNS = [
    r'^\s*"?alt"\s*:',
    r'^\s*"?category\s+l\d+"\s*:',
    r'^\s*"?condition"\s*:',
    r'^\s*"?featuredmedia"\s*:',
    r'^\s*"?formulation"\s*:',
    r'^\s*"?handle"\s*:',
    r'^\s*"?mpn"\s*:',
    r'^\s*"?name"\s*:',
    r'^\s*"?preference"\s*:',
    r'^\s*"?sku"\s*:',
    r'^\s*"?tags"\s*:',
    r'^\s*"?value"\s*:',
    r'^basename\s*:',
    r'^brandname\s*:',
    r'^heading\s*:',
    r'^l3categoryname\s*:',
    r'^link\s*:',
    r'^metakeywords\s*:',
    r'^ogtitle\s*:',
    r'^optiondisplayname\s*:',
    r'^optiondisplayvalue\s*:',
    r'^seodescription\s*:',
    r'^slug\s*:',
    r'^value:\$r',
    r'^\{\s*title\s*:'
]

INVALID_FUNCTIONS = {
    "invalid input / not an ingredient",
    "invalid input",
    "invalid/unrecognized ingredient",
    "unrecognized/invalid ingredient",
    "not an ingredient (formulation preference)",
    "brand/product line (not an ingredient)",
    "marketing/formulation claim"
}


def clean_ingredient_name(name):
    """Remove known trailing JSON formatting leftovers."""

    if not name:
        return name

    name = name.strip()

    # Example: almond oil"} -> almond oil
    name = re.sub(r'["\']\s*}\s*$', '', name)

    return name.strip()


def classify_record(name, function):
    """Classify records without deleting original information."""

    if not name or not name.strip():
        return "needs_review"

    cleaned_name = name.strip().lower()

    # Check known scraped metadata
    for pattern in METADATA_PATTERNS:
        if re.search(pattern, cleaned_name, re.IGNORECASE):
            return "excluded"

    # Check clearly invalid descriptions
    if function:
        if function.strip().lower() in INVALID_FUNCTIONS:
            return "excluded"

    # Ingredient names mixed with descriptions
    # Examples:
    # niacinamide : controls oil production
    # marula oil: softens
    # sunflower oil : exfoliates
    if re.search(r':\s+[a-z]', cleaned_name):
        return "needs_review"

    # Detect broken JSON fragments
    if any(char in cleaned_name for char in ['{', '}']):
        return "needs_review"

    # Square brackets can be valid in chemical names.
    # Only flag unbalanced brackets.
    if cleaned_name.count("[") != cleaned_name.count("]"):
        return "needs_review"

    return "valid_candidate"


def main():

    if not DB_PATH.exists():
        raise FileNotFoundError(f"Database not found: {DB_PATH}")

    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row

    cursor = connection.cursor()

    cursor.execute("""
        SELECT
            i.*,
            s.synonym
        FROM ingredients i
        LEFT JOIN synonyms s
            ON i.ingredient_id = s.ingredient_id
        ORDER BY i.ingredient_id
    """)

    rows = cursor.fetchall()
    connection.close()

    records = {}

    for row in rows:

        ingredient_id = row["ingredient_id"]

        if ingredient_id not in records:

            records[ingredient_id] = {
                key: row[key]
                for key in row.keys()
                if key != "synonym"
            }

            records[ingredient_id]["aliases"] = []

        synonym = row["synonym"]

        if synonym:
            synonym = synonym.strip()

            if synonym:
                records[ingredient_id]["aliases"].append(synonym)

    valid_candidates = []
    needs_review = []
    excluded_metadata = []

    for record in records.values():

        original_name = record.get("ingredient_name")

        # Preserve the original database name
        record["original_name"] = original_name

        # Create a cleaned name for validation
        cleaned_name = clean_ingredient_name(original_name)

        record["ingredient_name"] = cleaned_name

        category = classify_record(
            cleaned_name,
            record.get("function")
        )

        record["validation_status"] = category

        if category == "valid_candidate":
            valid_candidates.append(record)

        elif category == "needs_review":
            needs_review.append(record)

        else:
            excluded_metadata.append(record)

    # Save separate datasets
    output_files = {
        "valid_candidates.json": valid_candidates,
        "needs_review.json": needs_review,
        "excluded_metadata.json": excluded_metadata
    }

    for filename, data in output_files.items():

        output_path = OUTPUT_DIR / filename

        with open(output_path, "w", encoding="utf-8") as file:
            json.dump(
                data,
                file,
                indent=4,
                ensure_ascii=False
            )

    print("\nINGREDIENT VALIDATION COMPLETED")
    print("--------------------------------")
    print("Total unique records:", len(records))
    print("Valid candidates:", len(valid_candidates))
    print("Needs review:", len(needs_review))
    print("Excluded metadata:", len(excluded_metadata))

    print("\nFiles created:")

    for filename in output_files:
        print(filename)


if __name__ == "__main__":
    main()
