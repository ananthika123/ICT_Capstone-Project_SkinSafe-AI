
def _derive_safety_concerns(ingredient):
    """Derive documented concern labels from CureSkin/dataset safety flags."""
    derived = []
    if ingredient.get("fragrance") == 1:
        derived.append("Potential fragrance sensitivity")
    if ingredient.get("eu_allergen") == 1:
        derived.append("Recognized EU allergen")
    if str(ingredient.get("alcohol_type") or "").strip().lower() == "drying":
        derived.append("Drying alcohol")
    comedogenic = ingredient.get("comedogenic")
    if isinstance(comedogenic, (int, float)) and comedogenic >= 3:
        derived.append(f"Comedogenic rating {int(comedogenic)}/5")
    if ingredient.get("pregnancy_caution") == 1:
        derived.append("Pregnancy caution")
    return derived


def analyze_skin_compatibility(ingredient, skin_profile):

    skin_type = skin_profile.get("skin_type", "").strip().lower()

    skin_concerns = [
        concern.strip().lower()
        for concern in (
            skin_profile.get("skin_concerns")
            or skin_profile.get("concerns")
            or []
        )
    ]

    is_sensitive = (
        bool(skin_profile.get("sensitive"))
        or skin_type == "sensitive"
        or "sensitivity" in skin_concerns
    )
    is_acne_or_oily = (
        skin_type in ("oily", "combination", "acne-prone")
        or "acne" in skin_concerns
        or "oiliness" in skin_concerns
    )
    is_dry = skin_type == "dry" or "dryness" in skin_concerns

    suitable_skin = [
        skin.strip().lower()
        for skin in ingredient.get("skin_types", [])
    ]

    # Remove duplicate function descriptions
    functions = list(dict.fromkeys(
        function.strip()
        for function in ingredient.get("functions", [])
        if isinstance(function, str) and function.strip()
    ))

    # Remove duplicate documented concerns, including dataset safety flags
    raw_concerns = list(ingredient.get("concerns", [])) + _derive_safety_concerns(ingredient)
    documented_concerns = list(dict.fromkeys(
        concern.strip()
        for concern in raw_concerns
        if isinstance(concern, str) and concern.strip()
    ))

    has_safety_flags = any(
        ingredient.get(flag) is not None
        for flag in ("comedogenic", "fragrance", "eu_allergen", "alcohol_type", "pregnancy_caution")
    )

    # Check compatibility using validated skin-type data or dataset safety flags
    if suitable_skin:
        if "all" in suitable_skin or skin_type in suitable_skin:
            compatibility = "Generally compatible"
        else:
            compatibility = "Compatibility uncertain"
    elif has_safety_flags:
        comedogenic = ingredient.get("comedogenic")
        is_drying_alcohol = str(ingredient.get("alcohol_type") or "").strip().lower() == "drying"
        is_fragrance_or_allergen = (
            ingredient.get("fragrance") == 1 or ingredient.get("eu_allergen") == 1
        )
        high_comedogenic = isinstance(comedogenic, (int, float)) and comedogenic >= 3

        if (is_fragrance_or_allergen and is_sensitive) or (is_drying_alcohol and (is_sensitive or is_dry)) or (high_comedogenic and is_acne_or_oily):
            compatibility = "Compatibility uncertain"
        elif documented_concerns:
            compatibility = "Use with caution"
        else:
            compatibility = "Generally compatible"
    else:
        compatibility = "Insufficient data"

    personalized_notes = []

    function_text = " ".join(function.lower() for function in functions)

    if ingredient.get("fragrance") == 1 and is_sensitive:
        personalized_notes.append(
            "Contains fragrance, which may irritate sensitive skin"
        )
    if ingredient.get("eu_allergen") == 1:
        personalized_notes.append(
            "Listed as a recognized EU fragrance allergen"
        )
    if str(ingredient.get("alcohol_type") or "").strip().lower() == "drying" and (is_sensitive or is_dry):
        personalized_notes.append(
            "Contains drying alcohol, which may worsen dryness or irritation"
        )
    comedogenic = ingredient.get("comedogenic")
    if isinstance(comedogenic, (int, float)) and comedogenic >= 3 and is_acne_or_oily:
        personalized_notes.append(
            f"Comedogenic rating {int(comedogenic)}/5 may clog pores for oily or acne-prone skin"
        )

    # Acne-related information
    if "acne" in skin_concerns:
        if any(term in function_text for term in [
            "bha exfoliant",
            "keratolytic",
            "unclogs pores"
        ]):
            personalized_notes.append(
                "Contains an ingredient with exfoliating or pore-related functions"
            )

    # Sensitivity-related information
    if "sensitivity" in skin_concerns:
        if documented_concerns:
            personalized_notes.append(
                "Review documented concerns for possible irritation"
            )
        else:
            personalized_notes.append(
                "Check individual tolerance before use"
            )

    # Dryness-related information
    if "dryness" in skin_concerns:
        if any(term in function_text for term in [
            "humectant",
            "hydration",
            "moisturizer",
            "emollient"
        ]):
            personalized_notes.append(
                "Contains an ingredient with moisturizing or hydration-related functions"
            )

    return {
        "compatibility": compatibility,
        "functions": functions,
        "documented_concerns": documented_concerns,
        "personalized_notes": personalized_notes
    }
