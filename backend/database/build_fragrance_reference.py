
import json
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"

# General fragrance declarations
GENERAL_FRAGRANCE = [
    "fragrance",
    "parfum",
    "perfume",
    "perfume fragrance",
    "parfum fragrance",
    "fragrance parfum",
    "aroma"
]

# Records marked as EU allergens in your database.
# These are candidates pending verification of source definitions.
FRAGRANCE_ALLERGEN_CANDIDATES = [
    "alpha isomethyl ionone",
    "amyl cinnamal",
    "benzyl alcohol",
    "benzyl benzoate",
    "benzyl salicylate",
    "butylphenyl methylpropional",
    "cinnamal",
    "citral",
    "citronellol",
    "coumarin",
    "eugenol",
    "farnesol",
    "geraniol",
    "hexyl cinnamal",
    "hydroxycitronellal",
    "isoeugenol",
    "limonene",
    "linalool"
]

# Kept separate; not automatically classified as allergens.
ESSENTIAL_OILS_FOR_REVIEW = [
    "frankincense essential oil",
    "ylang ylang essential oil",
    "lavender essential oil",
    "tea tree essential oil",
    "geranium essential oil",
    "orange essential oil",
    "saffron essential oil",
    "spearmint essential oil",
    "vanilla essential oil",
    "white lily essential oil",
    "juniper berry essential oil",
    "moringa essential oil"
]

reference = {
    "general_fragrance_declarations": GENERAL_FRAGRANCE,
    "fragrance_allergen_candidates": FRAGRANCE_ALLERGEN_CANDIDATES,
    "essential_oils_for_review": ESSENTIAL_OILS_FOR_REVIEW,
    "source": "SkinSafe AI SQLite ingredient database",
    "validation_status": "Candidates require source and regulatory verification",
    "automatic_safety_claims": False
}

output_path = DATA_DIR / "fragrance_reference.json"

with open(output_path, "w", encoding="utf-8") as file:
    json.dump(reference, file, indent=4, ensure_ascii=False)

print("Fragrance reference created successfully!")
print("General fragrance declarations:",
      len(GENERAL_FRAGRANCE))
print("Allergen candidates:",
      len(FRAGRANCE_ALLERGEN_CANDIDATES))
print("Essential oils for review:",
      len(ESSENTIAL_OILS_FOR_REVIEW))
print("Saved to:", output_path)
