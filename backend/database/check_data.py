import re

from .db_loader import load_ingredient_database

database = load_ingredient_database()

metadata_patterns = [
    r'^\s*"?alt"\s*:',
    r'^\s*"?category\s+l\d+"\s*:',
    r'^\s*"?condition"\s*:',
    r'^\s*"?featuredmedia"\s*:',
    r'^\s*"?handle"\s*:',
    r'^\s*"?mpn"\s*:',
    r'^\s*"?name"\s*:',
    r'^\s*"?subcategory',
    r'^basename\s*:',
    r'^brandname\s*:',
    r'^l3categoryname\s*:',
    r'^optiondisplayname\s*:'
]

suspicious = []

for ingredient in database:
    name = ingredient["name"].strip().lower()

    if any(re.search(pattern, name) for pattern in metadata_patterns):
        suspicious.append(ingredient)

print("Total ingredients:", len(database))
print("Metadata-like records:", len(suspicious))

print("\nMetadata-like records:")

for item in suspicious:
    print(item["ingredient_id"], repr(item["name"]))

import json

# Save suspicious records separately for review
with open(
    "data/suspicious_ingredients.json",
    "w",
    encoding="utf-8"
) as file:
    json.dump(
        suspicious,
        file,
        indent=4,
        ensure_ascii=False
    )

print("\nSuspicious records saved successfully!")    