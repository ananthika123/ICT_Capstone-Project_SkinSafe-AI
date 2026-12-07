
import json
from pathlib import Path
from collections import defaultdict

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_PATH = BASE_DIR / "data" / "valid_candidates.json"

with open(DATA_PATH, "r", encoding="utf-8") as file:
    database = json.load(file)


def normalize_name(name):
    return " ".join(name.lower().strip().split())


name_groups = defaultdict(list)

for ingredient in database:
    name = ingredient.get("ingredient_name", "")

    if name:
        name_groups[normalize_name(name)].append(ingredient)

duplicates = {
    name: records
    for name, records in name_groups.items()
    if len(records) > 1
}

print("Total valid candidates:", len(database))
print("Duplicate name groups:", len(duplicates))

print("\nDUPLICATE INGREDIENT NAMES")
print("--------------------------")

for name, records in list(duplicates.items())[:30]:

    print("\nName:", name)

    for record in records:
        print(
            "ID:", record["ingredient_id"],
            "| Original:", repr(record.get("original_name"))
        )

# Check repeated aliases across different ingredient IDs
alias_groups = defaultdict(set)

for ingredient in database:
    ingredient_id = ingredient["ingredient_id"]

    for alias in ingredient.get("aliases", []):
        alias_name = normalize_name(alias)

        if alias_name:
            alias_groups[alias_name].add(ingredient_id)

duplicate_aliases = {
    alias: ids
    for alias, ids in alias_groups.items()
    if len(ids) > 1
}

print("\nDuplicate alias groups:", len(duplicate_aliases))
print("\nFirst 20 repeated aliases:")

for alias, ids in list(duplicate_aliases.items())[:20]:
    print(alias, "-> Ingredient IDs:", sorted(ids))


print("\nDETAILED DUPLICATE COMPARISON")
print("-----------------------------")

for name, records in duplicates.items():

    print("\nIngredient:", name)

    for record in records:

        print("\nIngredient ID:", record["ingredient_id"])
        print("Name:", record["ingredient_name"])
        print("Function:", record.get("function"))
        print("CAS Number:", record.get("casNo"))
        print("EC Number:", record.get("ecNo"))
        print("Comedogenic:", record.get("comedogenic"))
        print("Fragrance:", record.get("fragrance"))
        print("EU allergen:", record.get("eu_allergen"))
        print("References:", record.get("ingredient_id"))
        print("Aliases:", record.get("aliases"))
