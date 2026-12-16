
from services.allergen_components import (
    extract_ingredient_components,
    match_user_terms_against_ingredient,
    normalize_token,
)


def normalize_name(name):
    return normalize_token(name)


def check_conflicts(ingredient, skin_profile):
    """Check direct, alias, and hidden component-level allergy and avoid-list conflicts."""
    allergies = list(skin_profile.get("allergies", []) or [])
    if skin_profile.get("fragrance_free"):
        allergies = allergies + ["fragrance"]

    avoid_list = list(
        skin_profile.get("avoid_list", [])
        or skin_profile.get("avoid_ingredients", [])
        or []
    )

    allergy_matches, allergy_reasons = match_user_terms_against_ingredient(
        allergies, ingredient
    )
    avoid_matches, avoid_reasons = match_user_terms_against_ingredient(
        avoid_list, ingredient
    )

    component_info = extract_ingredient_components(ingredient)

    return {
        "allergy_conflict": len(allergy_matches) > 0,
        "avoid_list_conflict": len(avoid_matches) > 0,
        "allergy_matches": allergy_matches,
        "avoid_list_matches": avoid_matches,
        "conflict_reasons": list(dict.fromkeys(allergy_reasons + avoid_reasons)),
        "hidden_components": sorted(component_info["components"]),
    }
