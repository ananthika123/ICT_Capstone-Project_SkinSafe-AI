
from services.ingredient_matcher import (
    match_ingredient,
    build_ingredient_index
)
from services.skin_analyzer import analyze_skin_compatibility
from services.conflict_checker import check_conflicts


def analyze_ingredients(extracted_ingredients, database, skin_profile):

    results = []

    # Build the ingredient index only once
    ingredient_index = build_ingredient_index(database)

    for extracted_name in extracted_ingredients:

        # Step 1: Match OCR ingredient with database
        match_result = match_ingredient(
            extracted_name,
            index=ingredient_index
        )

        matched = match_result["matched"]

        # Step 2: Handle unknown ingredients
        if matched is None:

            results.append({
                "input": extracted_name,
                "matched_name": None,
                "confidence": match_result["confidence"],
                "status": match_result["status"],
                "message": "Ingredient could not be confidently identified",
                "functions": [],
                "concerns": [],
                "compatibility": "Cannot assess",
                "allergy_conflict": False,
                "avoid_list_conflict": False,
                "manual_review": True
            })

            continue

        # Step 3: Analyze skin compatibility
        skin_result = analyze_skin_compatibility(
            matched,
            skin_profile
        )

        # Step 4: Check allergy and avoid-list conflicts
        conflict_result = check_conflicts(
            matched,
            skin_profile
        )

        # Step 5: Prepare final result
        results.append({
            "input": extracted_name,
            "matched_name": matched["name"],
            "confidence": match_result["confidence"],
            "status": match_result["status"],
            "functions": skin_result["functions"],
            "concerns": skin_result["documented_concerns"],
            "compatibility": skin_result["compatibility"],
            "personalized_notes": skin_result["personalized_notes"],
            "allergy_conflict": conflict_result["allergy_conflict"],
            "avoid_list_conflict": conflict_result["avoid_list_conflict"],
            "allergy_matches": conflict_result["allergy_matches"],
            "avoid_list_matches": conflict_result["avoid_list_matches"],
            "manual_review": match_result["status"] == "needs_review"
        })

    return results
