
from services.allergen_components import detect_harmful_substances
from services.ingredient_matcher import (
    match_ingredient,
    build_ingredient_index
)
from services.skin_analyzer import analyze_skin_compatibility
from services.conflict_checker import check_conflicts


def analyze_ingredients(
    extracted_ingredients,
    database,
    skin_profile,
    ingredient_index=None,
):

    results = []

    # Build the ingredient index only once
    if ingredient_index is None:
        ingredient_index = build_ingredient_index(database)

    for extracted_name in extracted_ingredients:

        # Step 1: Match OCR ingredient with database
        match_result = match_ingredient(
            extracted_name,
            index=ingredient_index
        )

        matched = match_result["matched"]

        # Step 2: Handle unknown ingredients (still run component-level conflict checks on raw input)
        if matched is None:
            raw_ingredient = {
                "name": extracted_name,
                "aliases": [],
                "functions": [],
                "avoid_tags": [],
            }
            conflict_result = check_conflicts(raw_ingredient, skin_profile)
            harmful_result = detect_harmful_substances(raw_ingredient)
            notes = list(dict.fromkeys(
                list(conflict_result["conflict_reasons"]) + list(harmful_result["reasons"])
            ))

            results.append({
                "input": extracted_name,
                "matched_name": None,
                "confidence": match_result["confidence"],
                "status": match_result["status"],
                "message": "Ingredient could not be confidently identified",
                "functions": [],
                "concerns": list(harmful_result["categories"]),
                "compatibility": (
                    "Avoid (allergy conflict)"
                    if conflict_result["allergy_conflict"]
                    else "Avoid (in avoid-list)"
                    if conflict_result["avoid_list_conflict"]
                    else "Caution (harmful substance)"
                    if harmful_result["is_harmful"]
                    else "Cannot assess"
                ),
                "personalized_notes": notes,
                "allergy_conflict": conflict_result["allergy_conflict"],
                "avoid_list_conflict": conflict_result["avoid_list_conflict"],
                "allergy_matches": conflict_result["allergy_matches"],
                "avoid_list_matches": conflict_result["avoid_list_matches"],
                "conflict_reasons": conflict_result["conflict_reasons"],
                "harmful_substance": harmful_result["is_harmful"],
                "harmful_categories": harmful_result["categories"],
                "harmful_reasons": harmful_result["reasons"],
                "manual_review": True
            })

            continue

        # Step 3: Analyze skin compatibility
        skin_result = analyze_skin_compatibility(
            matched,
            skin_profile
        )

        # Step 4: Check allergy, avoid-list, and harmful-substance flags
        conflict_result = check_conflicts(
            matched,
            skin_profile
        )
        harmful_result = detect_harmful_substances(matched)

        compatibility = skin_result["compatibility"]
        if conflict_result["allergy_conflict"]:
            compatibility = "Avoid (allergy conflict)"
        elif conflict_result["avoid_list_conflict"]:
            compatibility = "Avoid (in avoid-list)"
        elif harmful_result["is_harmful"]:
            compatibility = "Caution (harmful substance)"

        concerns = list(dict.fromkeys(
            list(skin_result["documented_concerns"]) + list(harmful_result["categories"])
        ))
        personalized_notes = list(dict.fromkeys(
            list(skin_result["personalized_notes"])
            + list(conflict_result["conflict_reasons"])
            + list(harmful_result["reasons"])
        ))

        # Step 5: Prepare final result
        results.append({
            "input": extracted_name,
            "matched_name": matched["name"],
            "confidence": match_result["confidence"],
            "status": match_result["status"],
            "functions": skin_result["functions"],
            "concerns": concerns,
            "compatibility": compatibility,
            "personalized_notes": personalized_notes,
            "allergy_conflict": conflict_result["allergy_conflict"],
            "avoid_list_conflict": conflict_result["avoid_list_conflict"],
            "allergy_matches": conflict_result["allergy_matches"],
            "avoid_list_matches": conflict_result["avoid_list_matches"],
            "conflict_reasons": conflict_result["conflict_reasons"],
            "harmful_substance": harmful_result["is_harmful"],
            "harmful_categories": harmful_result["categories"],
            "harmful_reasons": harmful_result["reasons"],
            "manual_review": match_result["status"] == "needs_review"
        })

    return results
