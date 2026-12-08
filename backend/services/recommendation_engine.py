
import json
from pathlib import Path


# ==========================================
# LOAD FRAGRANCE REFERENCE
# ==========================================

BASE_DIR = Path(__file__).resolve().parent.parent
REFERENCE_PATH = BASE_DIR / "data" / "fragrance_reference.json"

with open(REFERENCE_PATH, "r", encoding="utf-8") as file:
    FRAGRANCE_REFERENCE = json.load(file)


GENERAL_FRAGRANCE = {
    "fragrance",
    "parfum",
    "perfume",
    "perfume fragrance",
    "parfum fragrance",
    "fragrance parfum",
    "aroma"
}


ALLERGEN_CANDIDATES = {
    name.lower().strip()
    for name in FRAGRANCE_REFERENCE[
        "fragrance_allergen_candidates"
    ]
}


# ==========================================
# CATEGORY PREFERENCES
# ==========================================

CATEGORY_PREFERENCES = {
    "acne": ["Cleanser", "Serum", "Exfoliator"],
    "oiliness": ["Cleanser", "Serum"],
    "dryness": ["Moisturizer"],
    "dehydration": ["Moisturizer", "Serum"],
    "sun protection": ["Sunscreen"],
    "pigmentation": ["Serum", "Sunscreen"],
    "dark spots": ["Serum", "Sunscreen"],
    "sensitivity": ["Moisturizer", "Cleanser"],
    "skin barrier": ["Moisturizer", "Serum"]
}


# ==========================================
# CONCERN-BASED INGREDIENT SCORING
# ==========================================

CONCERN_INGREDIENTS = {
    "acne": {
        "salicylic acid"
    },

    "oiliness": {
        "salicylic acid"
    },

    "dryness": {
        "glycerin",
        "panthenol"
    },

    "dehydration": {
        "glycerin",
        "panthenol"
    },

    "skin barrier": {
        "niacinamide",
        "panthenol"
    }
}


# ==========================================
# HELPFUL INGREDIENTS
# ==========================================

HELPFUL_INGREDIENTS = {
    "glycerin",
    "niacinamide",
    "ceramides",
    "panthenol"
}


# ==========================================
# INGREDIENT ALIASES
# ==========================================

INGREDIENT_ALIASES = {
    "parfum": "fragrance",
    "perfume": "fragrance",
    "glycerol": "glycerin",
    "glycerine": "glycerin"
}


# ==========================================
# NORMALIZATION
# ==========================================

def normalize(value):
    """Normalize ingredient names for comparison."""

    return " ".join(
        str(value or "").lower().strip().split()
    )


# ==========================================
# GET PRODUCT INGREDIENTS
# ==========================================

def get_product_ingredients(product):
    """Support sample and real database product formats."""

    ingredients = product.get("ingredients", [])

    normalized = set()

    for ingredient in ingredients:

        if isinstance(ingredient, dict):
            name = (
                ingredient.get("ingredient_name")
                or ingredient.get("raw_name")
            )
        else:
            name = ingredient

        name = normalize(name)

        if name:
            normalized.add(name)

    # Normalize known aliases
    expanded = set(normalized)

    for name in normalized:
        if name in INGREDIENT_ALIASES:
            expanded.add(INGREDIENT_ALIASES[name])

    return expanded


# ==========================================
# ALLERGY MATCHING
# ==========================================

def find_allergy_conflicts(product_ingredients, allergies):

    conflicts = set()

    for allergy in allergies:

        if allergy in {"fragrance", "parfum", "perfume"}:

            matches = product_ingredients & GENERAL_FRAGRANCE
            conflicts.update(matches)

        else:

            if allergy in product_ingredients:
                conflicts.add(allergy)

    return conflicts


# ==========================================
# GET CLEANED PRODUCT CATEGORY
# ==========================================

def get_product_category(product):

    category = product.get("normalized_category")

    if category:
        return category

    return "Unknown"


# ==========================================
# PRODUCT RECOMMENDATION
# ==========================================

def recommend_products(
    skin_profile,
    analyzed_ingredients=None,
    products=None,
    top_n=3
):

    if analyzed_ingredients is None:
        analyzed_ingredients = []

    if products is None:
        from .recommendation_data import SAMPLE_PRODUCTS
        products = SAMPLE_PRODUCTS

    # ======================================
    # USER ALLERGIES
    # ======================================

    allergies = {
        normalize(value)
        for value in skin_profile.get("allergies", [])
        if normalize(value)
    }

    # ======================================
    # USER AVOID LIST
    # ======================================

    avoid_list = {
        normalize(value)
        for value in (
            skin_profile.get("avoid_list", [])
            or skin_profile.get("avoid_ingredients", [])
        )
        if normalize(value)
    }

    # ======================================
    # ANALYSIS CONFLICTS
    # ======================================

    detected_allergies = set()
    detected_avoid = set()

    for item in analyzed_ingredients:

        matched_name = normalize(item.get("matched_name"))

        if not matched_name:
            continue

        if item.get("allergy_conflict") is True:
            detected_allergies.add(matched_name)

        if item.get("avoid_list_conflict") is True:
            detected_avoid.add(matched_name)

    # ======================================
    # BLOCKED INGREDIENTS
    # ======================================

    blocked_ingredients = (
        allergies
        | detected_allergies
        | avoid_list
        | detected_avoid
    )

    expanded_blocked = set(blocked_ingredients)

    for name in blocked_ingredients:

        if name in INGREDIENT_ALIASES:
            expanded_blocked.add(
                INGREDIENT_ALIASES[name]
            )

    # ======================================
    # USER SKIN PROFILE & PREFERENCES
    # ======================================

    skin_type = normalize(
        skin_profile.get("skin_type", "")
    )

    concerns = {
        normalize(value)
        for value in (
            skin_profile.get("concerns", [])
            or skin_profile.get("skin_concerns", [])
        )
        if normalize(value)
    }

    selected_category = normalize(
        skin_profile.get("category", "")
    )
    if selected_category in {"not specified", "other", "all", ""}:
        selected_category = ""

    preferred_categories_input = {
        normalize(value)
        for value in skin_profile.get("preferred_categories", [])
        if normalize(value)
    }

    fragrance_free = bool(skin_profile.get("fragrance_free", False))
    if fragrance_free:
        allergies = allergies | {"fragrance"}

    raw_budget = skin_profile.get("max_budget")
    max_budget = None
    if raw_budget not in (None, "", 0, "0"):
        try:
            parsed_budget = float(raw_budget)
            if parsed_budget > 0:
                max_budget = parsed_budget
        except (TypeError, ValueError):
            max_budget = None

    # Find preferred categories from user concerns
    preferred_categories = set()

    for concern in concerns:

        preferred_categories.update(
            CATEGORY_PREFERENCES.get(concern, [])
        )

    results = []

    # ======================================
    # PROCESS PRODUCTS
    # ======================================

    for product in products:

        product_category = get_product_category(product)
        normalized_product_category = normalize(product_category)

        # Strict category filter when user explicitly selects a category
        if selected_category and normalized_product_category != selected_category:
            continue

        if (
            not selected_category
            and preferred_categories_input
            and normalized_product_category not in preferred_categories_input
        ):
            continue

        product_price = product.get("price")
        if max_budget is not None and isinstance(product_price, (int, float)):
            if product_price > max_budget:
                continue

        product_ingredients = get_product_ingredients(product)

        # ==================================
        # ALLERGY CHECKING
        # ==================================

        allergy_conflicts = find_allergy_conflicts(
            product_ingredients,
            allergies | detected_allergies
        )

        # ==================================
        # AVOID-LIST CHECKING
        # ==================================

        avoid_conflicts = (
            product_ingredients & expanded_blocked
        ) - allergy_conflicts

        # Exclude products with known conflicts
        if allergy_conflicts or avoid_conflicts:
            continue

        score = 0
        reasons = []
        warnings = []

        # ==================================
        # CATEGORY-BASED SCORING
        # ==================================

        if selected_category and normalized_product_category == selected_category:
            score += 15
            reasons.append(f"Matches selected category: {product_category}")
        elif product_category in preferred_categories:

            score += 10

            reasons.append(
                f"Category matches selected concerns: "
                f"{product_category}"
            )

        if fragrance_free:
            reasons.append("Free of listed fragrance ingredients")

        if max_budget is not None:
            if isinstance(product_price, (int, float)):
                score += 10
                reasons.append(f"Within budget ({product_price})")
            else:
                warnings.append("Price data unavailable for budget filtering")

        # ==================================
        # SKIN TYPE MATCHING
        # ==================================

        product_skin_types = {
            normalize(value)
            for value in product.get("skin_types", [])
        }

        if skin_type and skin_type in product_skin_types:

            score += 20

            reasons.append(
                f"Suitable for {skin_type} skin"
            )

        # ==================================
        # SKIN CONCERN MATCHING
        # ==================================

        product_concerns = {
            normalize(value)
            for value in product.get("concerns", [])
        }

        matching_concerns = concerns & product_concerns

        if matching_concerns:

            score += 15 * len(matching_concerns)

            reasons.append(
                "Matches concerns: "
                + ", ".join(sorted(matching_concerns))
            )

        # ==================================
        # HELPFUL INGREDIENT MATCHING
        # ==================================

        matching_helpful = (
            product_ingredients & HELPFUL_INGREDIENTS
        )

        if matching_helpful:

            score += 5 * len(matching_helpful)

            reasons.append(
                "Contains: "
                + ", ".join(sorted(matching_helpful))
            )

        # ==================================
        # CONCERN-BASED INGREDIENT MATCHING
        # ==================================

        matching_concern_ingredients = set()

        for concern in concerns:

            relevant_ingredients = CONCERN_INGREDIENTS.get(
                concern,
                set()
            )

            matching_concern_ingredients.update(
                product_ingredients & relevant_ingredients
            )

        if matching_concern_ingredients:

            score += 5 * len(matching_concern_ingredients)

            reasons.append(
                "Contains ingredients associated with "
                "selected concerns: "
                + ", ".join(
                    sorted(matching_concern_ingredients)
                )
            )

        # ==================================
        # DATA WARNINGS
        # ==================================

        if not product_ingredients:

            warnings.append(
                "Ingredient information is unavailable"
            )

        if not product.get("ingredients_text"):

            warnings.append(
                "Full ingredient list is unavailable"
            )

        if product_category == "Unknown":

            warnings.append(
                "Product category is unavailable"
            )

        # ==================================
        # FINAL PRODUCT RESULT
        # ==================================

        results.append({

            "product_id": product.get("id"),

            "product_name": product.get(
                "name",
                "Unknown product"
            ),

            "brand": product.get("brand"),

            "category": product_category,

            "price": product_price,

            "score": score,

            "reasons": reasons,

            "warnings": warnings,

            "ingredients": sorted(product_ingredients),

            "image_url": product.get("image_url"),

            "product_url": product.get("url")
        })

    # ======================================
    # SORT RECOMMENDATIONS
    # ======================================

    results.sort(
        key=lambda item: item["score"],
        reverse=True
    )

    return results[:top_n]
