
def analyze_skin_compatibility(ingredient, skin_profile):

    skin_type = skin_profile.get("skin_type", "").lower()

    skin_concerns = [
        concern.lower()
        for concern in skin_profile.get("skin_concerns", [])
    ]

    suitable_skin = [
        skin.lower()
        for skin in ingredient.get("skin_types", [])
    ]

    functions = ingredient.get("functions", [])
    documented_concerns = ingredient.get("concerns", [])

    # Check compatibility with the user's skin type
    if "all" in suitable_skin or skin_type in suitable_skin:
        compatibility = "Generally compatible"
    else:
        compatibility = "Compatibility uncertain"

    personalized_notes = []

    # Personalized notes based on skin concerns
    if "acne" in skin_concerns:
        if "helps unclog pores" in [f.lower() for f in functions]:
            personalized_notes.append(
                "May be relevant for acne-related concerns"
            )

    if "sensitivity" in skin_concerns:
        if documented_concerns:
            personalized_notes.append(
                "Review potential irritation concerns carefully"
            )

    if "dryness" in skin_concerns:
        if "hydration" in [f.lower() for f in functions]:
            personalized_notes.append(
                "Contains a hydration-related ingredient"
            )

    return {
        "compatibility": compatibility,
        "functions": functions,
        "documented_concerns": documented_concerns,
        "personalized_notes": personalized_notes
    }
