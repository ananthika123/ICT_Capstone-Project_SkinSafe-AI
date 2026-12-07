
import json
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"

files = [
    "needs_review.json",
    "excluded_metadata.json"
]

for filename in files:

    path = DATA_DIR / filename

    with open(path, "r", encoding="utf-8") as file:
        records = json.load(file)

    print("\n==============================")
    print(filename)
    print("Total:", len(records))
    print("==============================")

    # Show all review records and first 20 excluded records
    display_records = records if filename == "needs_review.json" else records[:20]

    for record in display_records:
        print(
            "\nID:", record["ingredient_id"],
            "\nName:", repr(record["ingredient_name"]),
            "\nFunction:", repr(record.get("function"))
        )

# Check known colour-index examples
with open(DATA_DIR / "valid_candidates.json", "r", encoding="utf-8") as file:
    candidates = json.load(file)

candidate_names = {
    item["ingredient_name"].strip().lower()
    for item in candidates
    if item.get("ingredient_name")
}

print("\nColour-index validation:")
for name in ["basic red 1:1", "basic violet 11:1", "ci 77268:1"]:
    print(name, "->", "Found" if name in candidate_names else "Not found")
