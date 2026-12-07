
def analyze_skin_compatibility(ingredient, skin_profile):

    skin_type = skin_profile.get("skin_type", "").strip().lower()

    skin_concerns = [
        concern.strip().lower()
        for concern in skin_profile.get("skin_concerns", [])
    ]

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

    # Remove duplicate documented concerns
    documented_concerns = list(dict.fromkeys(
        concern.strip()
        for concern in ingredient.get("concerns", [])
        if isinstance(concern, str) and concern.strip()
    ))

    # Check compatibility only when validated skin-type data exists
    if suitable_skin:
        if "all" in suitable_skin or skin_type in suitable_skin:
            compatibility = "Generally compatible"
        else:
            compatibility = "Compatibility uncertain"
    else:
        compatibility = "Insufficient data"

    personalized_notes = []

    function_text = " ".join(function.lower() for function in functions)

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
