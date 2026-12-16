
import re
from rapidfuzz import process, fuzz

NON_INGREDIENT_RE = re.compile(
    r"(for\s*external\s*use|external\s*use\s*only|store\s*in\s*a?\s*cool|cool\s*(?:&|and)?\s*dry|"
    r"ma[dqg]e\s*(?:in\s*)?india|keep\s*out\s*of\s*reach|manufactured\s*by|marketed\s*by|"
    r"distributed\s*by|batch\s*no|net\s*(?:wt|vol)|directions?\s*:|warnings?\s*:|ad+o?ress\s*of)",
    re.I,
)

_OCR_WORD_FIXES = {
    "alog": "aloe",
    "aloevara": "aloe vera",
    "creen": "green",
    "qreen": "green",
    "salicyllc": "salicylic",
    "salicyltc": "salicylic",
    "hylauronic": "hyaluronic",
    "niacinimide": "niacinamide",
    "extarct": "extract",
    "extrct": "extract",
    "julce": "juice",
    "vitanin": "vitamin",
}
_OCR_WORD_RE = re.compile(
    r"\b(" + "|".join(re.escape(k) for k in _OCR_WORD_FIXES) + r")\b",
    re.I,
)

COMMON_INCI_FALLBACKS = {
    "aloe vera juice": ("aloe barbadensis leaf juice", "aloe barbadensis leaf extract", "aloe barbadensis", "aloe vera"),
    "aloe vera leaf juice": ("aloe barbadensis leaf juice", "aloe barbadensis leaf extract", "aloe vera"),
    "aloe vera extract": ("aloe barbadensis leaf extract", "aloe barbadensis leaf juice", "aloe vera"),
    "aloe vera": ("aloe barbadensis leaf juice", "aloe barbadensis leaf extract", "aloe barbadensis"),
    "green tea extract": ("camellia sinensis leaf extract", "camellia sinensis extract", "camellia sinensis"),
    "green tea leaf extract": ("camellia sinensis leaf extract", "camellia sinensis extract"),
    "cica extract": ("centella asiatica extract", "centella asiatica leaf extract", "centella asiatica"),
    "cica": ("centella asiatica extract", "centella asiatica leaf extract", "centella asiatica"),
    "gotu kola extract": ("centella asiatica extract", "centella asiatica"),
    "vitamin e": ("tocopherol", "tocopheryl acetate"),
    "vitamin c": ("ascorbic acid", "3 o ethyl ascorbic acid", "sodium ascorbyl phosphate"),
    "vitamin b3": ("niacinamide",),
    "vitamin b5": ("panthenol",),
}


def _repair_ocr_typos(text):
    return _OCR_WORD_RE.sub(lambda m: _OCR_WORD_FIXES[m.group(1).lower()], text)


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

    # Skip obvious non-ingredient warning/instruction sentences so they never fuzzy-match
    if (
        len(extracted_name) > 80
        or len(extracted_name.split()) > 8
        or NON_INGREDIENT_RE.search(extracted_name)
    ):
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

    # 1. Exact name or synonym match (including repaired OCR spelling and common INCI aliases)
    repaired_name = _repair_ocr_typos(extracted_name)
    lookup_keys = [extracted_name]
    if repaired_name != extracted_name:
        lookup_keys.append(repaired_name)
    for alt_key in COMMON_INCI_FALLBACKS.get(repaired_name, ()):
        if alt_key not in lookup_keys:
            lookup_keys.append(alt_key)

    for key in lookup_keys:
        if key in index:
            matches = index[key]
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

    fuzzy_query = repaired_name

    # 2. Fuzzy matching (guard against short queries matching unrelated long multi-ingredient strings)
    candidates = list(index.keys())
    raw_results = process.extract(
        fuzzy_query,
        candidates,
        scorer=fuzz.token_sort_ratio,
        limit=10,
    )
    wratio_results = process.extract(
        fuzzy_query,
        candidates,
        scorer=fuzz.WRatio,
        limit=10,
    )

    merged_scores = {}
    for alias, t_score, _ in raw_results:
        merged_scores[alias] = max(merged_scores.get(alias, 0.0), float(t_score))
    q_len = len(fuzzy_query)
    for alias, w_score, _ in wratio_results:
        a_len = max(1, len(alias))
        len_ratio = q_len / a_len
        # Only allow WRatio's partial-substring scoring when query and alias lengths are comparable
        if 0.6 <= len_ratio <= 1.65 and not alias.endswith('"'):
            merged_scores[alias] = max(merged_scores.get(alias, 0.0), float(w_score))

    results = sorted(
        ((alias, sc, None) for alias, sc in merged_scores.items()),
        key=lambda item: item[1],
        reverse=True,
    )[:5]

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
    query_tokens = set(fuzzy_query.split())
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
