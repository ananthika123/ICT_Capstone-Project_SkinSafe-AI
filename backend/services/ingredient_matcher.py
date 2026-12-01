
from rapidfuzz import process, fuzz


def normalize_text(text):
    """Clean ingredient text before matching."""
    return text.lower().strip().replace("-", " ")


def match_ingredient(extracted_name, database):

    extracted_name = normalize_text(extracted_name)

    # Build a dictionary containing ingredient names and aliases
    choices = {}

    for ingredient in database:

        # Add the official ingredient name
        choices[normalize_text(ingredient["name"])] = ingredient

        # Add alternative names
        for alias in ingredient.get("aliases", []):
            choices[normalize_text(alias)] = ingredient

    # If database is empty
    if not choices:
        return {
            "input": extracted_name,
            "matched": None,
            "confidence": 0,
            "status": "unknown"
        }

    # Find the closest matching ingredient
    result = process.extractOne(
        extracted_name,
        list(choices.keys()),
        scorer=fuzz.WRatio
    )

    if result is None:
        return {
            "input": extracted_name,
            "matched": None,
            "confidence": 0,
            "status": "unknown"
        }

    matched_alias, score, _ = result

    matched_ingredient = choices[matched_alias]

    # Decide match status based on score
    if score >= 90:
        status = "high_confidence"

    elif score >= 75:
        status = "needs_review"

    else:
        status = "unknown"
        matched_ingredient = None

    return {
        "input": extracted_name,
        "matched": matched_ingredient,
        "confidence": round(score, 2),
        "status": status
    }
