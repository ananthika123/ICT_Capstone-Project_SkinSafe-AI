
from rapidfuzz import process, fuzz


def normalize_text(text):
    """Clean ingredient text before matching."""
    if not text:
        return ""

    return " ".join(
        text.lower().strip().replace("-", " ").split()
    )


def same_ingredient(first, second):
    """Check whether two records refer to the same ingredient."""
    first_id = first.get("ingredient_id")
    second_id = second.get("ingredient_id")

    if first_id is not None and second_id is not None:
        return first_id == second_id

    return normalize_text(first.get("name")) == normalize_text(
        second.get("name")
    )


def build_ingredient_index(database):
    """Build the ingredient lookup dictionary once."""
    choices = {}

    for ingredient in database:
        name = normalize_text(ingredient.get("name"))

        if name:
            choices.setdefault(name, []).append(ingredient)

        for alias in ingredient.get("aliases", []):
            alias = normalize_text(alias)

            if alias:
                choices.setdefault(alias, []).append(ingredient)

    # Remove duplicate ingredient records
    for key, ingredients in choices.items():
        unique = []

        for ingredient in ingredients:
            if not any(
                same_ingredient(ingredient, item)
                for item in unique
            ):
                unique.append(ingredient)

        choices[key] = unique

    return choices


def match_ingredient(extracted_name, database=None, index=None):
    """Match an extracted ingredient using a reusable index."""

    extracted_name = normalize_text(extracted_name)

    if not extracted_name:
        return {
            "input": extracted_name,
            "matched": None,
            "confidence": 0,
            "status": "unknown"
        }

    # Build the index only when one is not supplied
    if index is None:
        if not database:
            return {
                "input": extracted_name,
                "matched": None,
                "confidence": 0,
                "status": "unknown"
            }

        index = build_ingredient_index(database)

    if not index:
        return {
            "input": extracted_name,
            "matched": None,
            "confidence": 0,
            "status": "unknown"
        }

    # 1. Exact name or synonym match
    if extracted_name in index:
        matches = index[extracted_name]

        if len(matches) == 1:
            return {
                "input": extracted_name,
                "matched": matches[0],
                "confidence": 100.0,
                "status": "high_confidence"
            }

        return {
            "input": extracted_name,
            "matched": None,
            "confidence": 100.0,
            "status": "needs_review"
        }

    # 2. Fuzzy matching
    results = process.extract(
        extracted_name,
        list(index.keys()),
        scorer=fuzz.WRatio,
        limit=5
    )

    if not results:
        return {
            "input": extracted_name,
            "matched": None,
            "confidence": 0,
            "status": "unknown"
        }

    best_alias, score, _ = results[0]
    matched_ingredient = index[best_alias][0]

    # Detect partial ingredient names
    query_tokens = set(extracted_name.split())
    candidate_tokens = set(best_alias.split())

    partial_name = query_tokens < candidate_tokens

    # Detect similarly scored, different ingredients
    ambiguous = False

    for alias, second_score, _ in results[1:]:
        second_ingredient = index[alias][0]

        if (
            not same_ingredient(
                matched_ingredient, second_ingredient
            )
            and score - second_score < 5
        ):
            ambiguous = True
            break

    # 3. Decide match status
    if score >= 90 and not partial_name and not ambiguous:
        status = "high_confidence"
        matched = matched_ingredient

    elif score >= 75:
        status = "needs_review"
        matched = matched_ingredient

    else:
        status = "unknown"
        matched = None

    return {
        "input": extracted_name,
        "matched": matched,
        "confidence": round(score, 2),
        "status": status
    }
