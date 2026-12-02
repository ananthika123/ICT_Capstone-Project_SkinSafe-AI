import sqlite3
from collections import defaultdict
from pathlib import Path

from services.ingredient_analysis import analyze_ingredients


def load_database_from_skinsafe_db():
    """Load ingredients and synonyms from Member 1's dataset/final/skinsafe.db."""
    db_path = Path(__file__).resolve().parents[1] / "dataset" / "final" / "skinsafe.db"
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    try:
        synonyms_by_id = defaultdict(list)
        for row in conn.execute("SELECT synonym, ingredient_id FROM synonyms"):
            if row["synonym"]:
                synonyms_by_id[row["ingredient_id"]].append(row["synonym"])

        database = []
        for row in conn.execute(
            """
            SELECT ingredient_id, ingredient_name, function, comedogenic,
                   fragrance, eu_allergen, alcohol_type, fa_trigger, pregnancy_caution
            FROM ingredients
            """
        ):
            functions = [f.strip() for f in (row["function"] or "").split(",") if f.strip()]
            concerns = []
            avoid_tags = []

            if row["fragrance"] == 1:
                concerns.append("potential fragrance sensitivity")
                avoid_tags.append("fragrance")
            if row["eu_allergen"] == 1:
                concerns.append("recognized EU allergen")
                avoid_tags.append("allergen")
            if (row["alcohol_type"] or "").lower() == "drying":
                concerns.append("drying alcohol")
                avoid_tags.append("alcohol")
            if (row["comedogenic"] or 0) >= 3:
                concerns.append(f"comedogenic rating {int(row['comedogenic'])}/5")
            if row["fa_trigger"] == 1:
                concerns.append("potential fungal-acne trigger")
            if row["pregnancy_caution"] == 1:
                concerns.append("pregnancy caution")

            skin_types = ["all"]
            if (row["comedogenic"] or 0) >= 3:
                skin_types = ["dry", "normal"]

            database.append({
                "name": row["ingredient_name"],
                "aliases": synonyms_by_id.get(row["ingredient_id"], []),
                "functions": functions,
                "concerns": concerns,
                "skin_types": skin_types,
                "avoid_tags": avoid_tags,
            })
        return database
    finally:
        conn.close()


if __name__ == "__main__":
    database = load_database_from_skinsafe_db()

    skin_profile = {
        "skin_type": "oily",
        "skin_concerns": ["acne", "sensitivity"],
        "allergies": ["fragrance"],
        "avoid_list": ["alcohol"],
    }

    ocr_ingredients = [
        "Niacinimide",
        "Salicilic acid",
        "Parfum",
        "Glycerol",
        "Unknown XYZ ingredient",
    ]

    results = analyze_ingredients(ocr_ingredients, database, skin_profile)

    for result in results:
        print("\n" + "=" * 50)
        print("OCR Input:", result["input"])
        print("Matched Ingredient:", result["matched_name"])
        print("Confidence:", result["confidence"])
        print("Status:", result["status"])
        print("Functions:", result["functions"])
        print("Concerns:", result["concerns"])
        print("Compatibility:", result["compatibility"])
        print("Allergy Conflict:", result["allergy_conflict"])
        print("Avoid-list Conflict:", result["avoid_list_conflict"])
        print("Manual Review:", result["manual_review"])
        if result.get("personalized_notes"):
            print("Personalized Notes:", result["personalized_notes"])
