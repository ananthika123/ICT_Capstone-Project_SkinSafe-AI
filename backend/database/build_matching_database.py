
import json
from pathlib import Path
from collections import defaultdict

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"

INPUT_PATH = DATA_DIR / "valid_candidates.json"

with open(INPUT_PATH, "r", encoding="utf-8") as file:
    records = json.load(file)


def normalize_name(name):
    return " ".join(name.lower().strip().split())


def clean_alias(alias):
    if not alias:
        return ""

    return alias.strip().rstrip('"}').strip()


# Group records by normalized ingredient name
groups = defaultdict(list)

for record in records:

    name = record.get("ingredient_name", "")

    if not name:
        continue

    normalized = normalize_name(name)

    # Oil free is a formulation descriptor, not an ingredient
    if normalized == "oil free":
        continue

    groups[normalized].append(record)


matching_database = []
duplicate_audit = []

for normalized_name, group in groups.items():

    # Prefer records containing more useful identification data
    def completeness_score(record):

        fields = [
            "casNo",
            "ecNo",
            "pubchem_cid",
            "function",
            "comedogenic",
            "fragrance",
            "eu_allergen",
            "alcohol_type"
        ]

        score = 0

        for field in fields:
            value = record.get(field)

            if value is not None and value != "":
                score += 1

        return score

    # Select the most informative record as canonical
    canonical = max(
        group,
        key=completeness_score
    )

    aliases = set()

    for record in group:

        original_name = record.get("original_name", "")
        cleaned_name = record.get("ingredient_name", "")

        if cleaned_name and normalize_name(cleaned_name) != normalized_name:
            aliases.add(cleaned_name.strip())

        if original_name:
            aliases.add(clean_alias(original_name))

        for alias in record.get("aliases", []):
            cleaned = clean_alias(alias)

            if cleaned and normalize_name(cleaned) != normalized_name:
                aliases.add(cleaned)

    aliases.discard(normalized_name)

    # Preserve functions from all grouped records
    functions = set()

    for record in group:

        function = record.get("function")

        if function:
            for item in function.split("|"):
                item = item.strip()

                if item:
                    functions.add(item)

    matching_record = {
        "ingredient_id": canonical["ingredient_id"],
        "source_ingredient_ids": [
            record["ingredient_id"] for record in group
        ],
        "name": canonical["ingredient_name"],
        "aliases": sorted(aliases),
        "functions": sorted(functions),
        "concerns": [],
        "skin_types": [],
        "avoid_tags": [],
        "casNo": canonical.get("casNo"),
        "ecNo": canonical.get("ecNo"),
        "comedogenic": canonical.get("comedogenic"),
        "fragrance": canonical.get("fragrance"),
        "eu_allergen": canonical.get("eu_allergen"),
        "alcohol_type": canonical.get("alcohol_type"),
        "pregnancy_caution": canonical.get("pregnancy_caution")
    }

    matching_database.append(matching_record)

    if len(group) > 1:

        duplicate_audit.append({
            "normalized_name": normalized_name,
            "source_records": group,
            "selected_ingredient_id": canonical["ingredient_id"]
        })


# Save non-ingredient descriptors separately
oil_free_records = [
    record for record in records
    if normalize_name(record.get("ingredient_name", "")) == "oil free"
]

output_files = {
    "matching_ingredients.json": matching_database,
    "duplicate_audit.json": duplicate_audit,
    "non_ingredient_descriptors.json": oil_free_records
}

for filename, data in output_files.items():

    with open(DATA_DIR / filename, "w", encoding="utf-8") as file:
        json.dump(data, file, indent=4, ensure_ascii=False)


print("\nMATCHING DATABASE CREATED")
print("-------------------------")
print("Original candidate records:", len(records))
print("Unique matching records:", len(matching_database))
print("Duplicate groups:", len(duplicate_audit))
print("Oil-free descriptors:", len(oil_free_records))

print("\nFiles created:")
for filename in output_files:
    print(filename)
