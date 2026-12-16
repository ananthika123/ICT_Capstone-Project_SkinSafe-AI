
import json
from pathlib import Path

from services.allergen_components import (
    HIGH_RISK_HARMFUL_CATEGORIES,
    build_ingredient_metadata_index,
    detect_harmful_substances,
    load_default_ingredient_metadata,
    match_user_terms_against_ingredient,
    normalize_token,
)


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
    "dryness": ["Moisturizer", "Serum"],
    "dehydration": ["Moisturizer", "Serum"],
    "sun protection": ["Sunscreen"],
    "pigmentation": ["Serum", "Sunscreen"],
    "dark spots": ["Serum", "Sunscreen"],
    "uneven skin tone": ["Serum", "Sunscreen", "Exfoliator"],
    "dull skin": ["Serum", "Exfoliator"],
    "fine lines": ["Serum", "Moisturizer"],
    "sensitivity": ["Moisturizer", "Serum", "Cleanser"],
    "sensitive skin": ["Moisturizer", "Serum", "Cleanser"],
    "redness": ["Moisturizer", "Serum"],
    "skin barrier": ["Moisturizer", "Serum"],
}


# ==========================================
# CONCERN-BASED INGREDIENT SCORING
# ==========================================

CONCERN_INGREDIENTS = {
    "acne": {
        "salicylic acid",
        "niacinamide",
        "zinc pca",
        "azelaic acid",
        "benzoyl peroxide",
        "retinol",
        "retinal",
        "bakuchiol",
        "lactic acid",
        "glycolic acid",
        "mandelic acid",
        "centella asiatica extract",
        "madecassoside",
        "sulfur",
    },
    "oiliness": {
        "niacinamide",
        "salicylic acid",
        "zinc pca",
        "azelaic acid",
        "kaolin",
        "bentonite",
        "camellia sinensis leaf extract",
        "green tea",
    },
    "dryness": {
        "hyaluronic acid",
        "sodium hyaluronate",
        "hydrolyzed hyaluronic acid",
        "glycerin",
        "panthenol",
        "ceramide np",
        "ceramide ap",
        "ceramide eop",
        "ceramides",
        "squalane",
        "betaine",
        "urea",
        "allantoin",
        "butyrospermum parkii butter",
    },
    "dehydration": {
        "hyaluronic acid",
        "sodium hyaluronate",
        "hydrolyzed hyaluronic acid",
        "glycerin",
        "panthenol",
        "betaine",
        "polyglutamic acid",
        "trehalose",
        "squalane",
    },
    "pigmentation": {
        "alpha-arbutin",
        "alpha arbutin",
        "niacinamide",
        "ascorbic acid",
        "3-o-ethyl ascorbic acid",
        "sodium ascorbyl phosphate",
        "magnesium ascorbyl phosphate",
        "ascorbyl glucoside",
        "tranexamic acid",
        "kojic acid",
        "azelaic acid",
        "glycyrrhiza glabra root extract",
        "glycolic acid",
        "lactic acid",
        "retinol",
    },
    "dark spots": {
        "alpha-arbutin",
        "alpha arbutin",
        "niacinamide",
        "ascorbic acid",
        "3-o-ethyl ascorbic acid",
        "sodium ascorbyl phosphate",
        "ascorbyl glucoside",
        "tranexamic acid",
        "kojic acid",
        "azelaic acid",
        "glycyrrhiza glabra root extract",
        "glycolic acid",
        "retinol",
    },
    "uneven skin tone": {
        "niacinamide",
        "ascorbic acid",
        "3-o-ethyl ascorbic acid",
        "alpha-arbutin",
        "alpha arbutin",
        "azelaic acid",
        "tranexamic acid",
        "glycolic acid",
        "lactic acid",
        "retinol",
    },
    "dull skin": {
        "ascorbic acid",
        "3-o-ethyl ascorbic acid",
        "ascorbyl glucoside",
        "niacinamide",
        "glycolic acid",
        "lactic acid",
        "ferulic acid",
        "alpha-arbutin",
        "glutathione",
        "resveratrol",
    },
    "fine lines": {
        "retinol",
        "retinal",
        "retinyl palmitate",
        "bakuchiol",
        "palmitoyl tripeptide-1",
        "palmitoyl tetrapeptide-7",
        "acetyl hexapeptide-8",
        "copper tripeptide-1",
        "niacinamide",
        "ascorbic acid",
        "hyaluronic acid",
        "sodium hyaluronate",
        "adenosine",
    },
    "sensitivity": {
        "panthenol",
        "ceramide np",
        "ceramide ap",
        "ceramide eop",
        "ceramides",
        "centella asiatica extract",
        "madecassoside",
        "asiaticoside",
        "allantoin",
        "squalane",
        "bisabolol",
        "avena sativa kernel extract",
        "beta-glucan",
        "niacinamide",
    },
    "sensitive skin": {
        "panthenol",
        "ceramide np",
        "ceramide ap",
        "ceramide eop",
        "ceramides",
        "centella asiatica extract",
        "madecassoside",
        "asiaticoside",
        "allantoin",
        "squalane",
        "bisabolol",
        "avena sativa kernel extract",
        "beta-glucan",
        "niacinamide",
    },
    "redness": {
        "centella asiatica extract",
        "madecassoside",
        "azelaic acid",
        "niacinamide",
        "panthenol",
        "allantoin",
        "bisabolol",
        "ceramide np",
        "ceramides",
        "avena sativa kernel extract",
    },
    "skin barrier": {
        "ceramide np",
        "ceramide ap",
        "ceramide eop",
        "ceramides",
        "niacinamide",
        "panthenol",
        "squalane",
        "cholesterol",
        "phytosphingosine",
        "centella asiatica extract",
        "allantoin",
    },
    "sun protection": {
        "avobenzone",
        "butyl methoxydibenzoylmethane",
        "octocrylene",
        "homosalate",
        "ethylhexyl methoxycinnamate",
        "ethylhexyl salicylate",
        "zinc oxide",
        "titanium dioxide",
        "bis-ethylhexyloxyphenol methoxyphenyl triazine",
        "ethylhexyl triazone",
    },
}


# ==========================================
# HELPFUL INGREDIENTS & ACTIVE FAMILIES
# ==========================================

HELPFUL_INGREDIENTS = {
    "glycerin",
    "niacinamide",
    "ceramides",
    "panthenol",
}

ACTIVE_FAMILY_MAP = {
    "hyaluronic acid": "hyaluronic acid",
    "sodium hyaluronate": "hyaluronic acid",
    "hydrolyzed hyaluronic acid": "hyaluronic acid",
    "sodium acetylated hyaluronate": "hyaluronic acid",
    "ascorbic acid": "vitamin c",
    "l-ascorbic acid": "vitamin c",
    "3-o-ethyl ascorbic acid": "vitamin c",
    "ethyl ascorbic acid": "vitamin c",
    "ascorbyl glucoside": "vitamin c",
    "sodium ascorbyl phosphate": "vitamin c",
    "magnesium ascorbyl phosphate": "vitamin c",
    "tetrahexyldecyl ascorbate": "vitamin c",
    "ceramides": "ceramides",
    "ceramide np": "ceramides",
    "ceramide ap": "ceramides",
    "ceramide eop": "ceramides",
    "ceramide 3": "ceramides",
    "alpha-arbutin": "alpha-arbutin",
    "alpha arbutin": "alpha-arbutin",
    "arbutin": "alpha-arbutin",
    "retinol": "retinoid",
    "retinal": "retinoid",
    "retinaldehyde": "retinoid",
    "retinyl palmitate": "retinoid",
    "hydroxypinacolone retinoate": "retinoid",
}

CONCERN_NAME_KEYWORDS = {
    "acne": ("acne", "blemish", "salicylic", "clarifying", "clear", "pore"),
    "oiliness": ("oil control", "oil-free", "matte", "mattifying", "pore", "niacinamide", "salicylic"),
    "dryness": ("hydrat", "moisture", "hyaluronic", "ceramide", "nourish", "barrier"),
    "dehydration": ("hydrat", "hyaluronic", "plump", "moisture", "b5"),
    "pigmentation": ("brighten", "dark spot", "arbutin", "vitamin c", "niacinamide", "radiance", "tone"),
    "dark spots": ("dark spot", "brighten", "arbutin", "vitamin c", "tranexamic", "corrector"),
    "uneven skin tone": ("tone", "brighten", "vitamin c", "niacinamide", "arbutin", "glow"),
    "dull skin": ("glow", "radiance", "brighten", "vitamin c", "resurfacing"),
    "fine lines": ("retinol", "peptide", "anti-aging", "firming", "wrinkle", "collagen"),
    "sensitivity": ("calm", "sooth", "sensitive", "barrier", "cica", "centella", "gentle"),
    "sensitive skin": ("calm", "sooth", "sensitive", "barrier", "cica", "centella", "gentle"),
    "redness": ("calm", "sooth", "redness", "cica", "centella", "azelaic", "relief"),
    "skin barrier": ("barrier", "ceramide", "repair", "cica", "panthenol", "b5"),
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
# FORMULATION CUES & BASE SOLVENTS
# ==========================================

CLEANSING_SURFACTANTS = {
    "sodium laureth sulfate",
    "sodium lauryl sulfate",
    "ammonium lauryl sulfate",
    "ammonium laureth sulfate",
    "cocamidopropyl betaine",
    "sodium cocoyl isethionate",
    "sodium cocoyl glutamate",
    "disodium cocoyl glutamate",
    "sodium lauroyl glutamate",
    "sodium lauroyl methyl isethionate",
    "potassium cocoyl glycinate",
    "sodium cocoyl glycinate",
    "sodium coco-sulfate",
    "sodium coco sulfate",
    "disodium cocoamphodiacetate",
    "sodium cocoamphoacetate",
    "caprylyl/capryl glucoside",
    "coco-glucoside",
    "coco glucoside",
    "decyl glucoside",
    "lauryl glucoside",
    "sodium lauroyl sarcosinate",
    "sodium methyl cocoyl taurate",
    "disodium laureth sulfosuccinate",
    "sodium c14-16 olefin sulfonate",
    "cocamide dea",
    "cocamide mea",
    "poloxamer 184",
    "peg-6 caprylic/capric glycerides",
}

NON_CLEANSER_COSING_FUNCTIONS = {
    "gel forming",
    "viscosity controlling",
    "emulsion stabilising",
    "binding",
    "film forming",
    "humectant",
    "emollient",
    "skin protecting",
    "solvent",
    "buffering",
    "chelating",
}

UV_FILTERS = {
    "avobenzone",
    "butyl methoxydibenzoylmethane",
    "octocrylene",
    "homosalate",
    "ethylhexyl methoxycinnamate",
    "ethylhexyl salicylate",
    "octinoxate",
    "octisalate",
    "oxybenzone",
    "benzophenone-3",
    "bis-ethylhexyloxyphenol methoxyphenyl triazine",
    "diethylamino hydroxybenzoyl hexyl benzoate",
    "ethylhexyl triazone",
    "ensulizole",
    "phenylbenzimidazole sulfonic acid",
    "terephthalylidene dicamphor sulfonic acid",
    "drometrizole trisiloxane",
    "methylene bis-benzotriazolyl tetramethylbutylphenol",
    "polysilicone-15",
    "diethylhexyl butamido triazone",
    "isoamyl p-methoxycinnamate",
}

BASE_FILLER_INGREDIENTS = {
    "aqua",
    "water",
    "butylene glycol",
    "propanediol",
    "pentylene glycol",
    "caprylyl glycol",
    "hexylene glycol",
    "dipropylene glycol",
    "methylpropanediol",
    "1,2-hexanediol",
    "dimethyl isosorbide",
    "ethoxydiglycol",
    "glycereth-26",
    "phenoxyethanol",
    "ethylhexylglycerin",
    "hydroxyacetophenone",
    "disodium edta",
    "tetrasodium edta",
    "tetrasodium glutamate diacetate",
    "sodium gluconate",
    "sodium hydroxide",
    "citric acid",
    "xanthan gum",
    "carbomer",
    "sodium benzoate",
    "potassium sorbate",
    "polysorbate 20",
    "peg-40 hydrogenated castor oil",
}

HELPER_ONLY_FUNCTIONS = {
    "solvent",
    "solvent / vehicle",
    "solvent/vehicle",
    "viscosity controlling",
    "buffering",
    "chelating",
    "preservative",
    "emulsion stabilising",
    "gel forming",
    "binding",
    "surfactant - emulsifying",
    "opacifying",
    "antimicrobial",
}


FACIAL_SKINCARE_CATEGORIES = {
    "moisturizer",
    "cleanser",
    "serum",
    "sunscreen",
    "toner",
    "exfoliator",
    "eye cream",
    "face mask",
}


def is_cleansing_surfactant_ingredient(names, functions):
    """Return True only when ingredient names or CosIng functions indicate a rinse-off cleansing surfactant."""
    norm_names = {normalize(n) for n in (names or []) if normalize(n)}
    if norm_names & CLEANSING_SURFACTANTS:
        return True

    norm_fns = {normalize(fn) for fn in (functions or []) if normalize(fn)}
    return (
        "surfactant - cleansing" in norm_fns
        and bool(norm_fns & {"cleansing", "foaming"})
        and not bool(norm_fns & NON_CLEANSER_COSING_FUNCTIONS)
    )


def is_uv_filter_ingredient(names, functions):
    """Return True when ingredient names or CosIng functions indicate a dedicated UV filter."""
    norm_names = {normalize(n) for n in (names or []) if normalize(n)}
    if norm_names & UV_FILTERS:
        return True

    if any(n.endswith("extract") or n.endswith("lysate") for n in norm_names):
        return False

    norm_fns = {normalize(fn) for fn in (functions or []) if normalize(fn)}
    if "uv filter" not in norm_fns:
        return False

    return not any("fragrance" in fn or "perfuming" in fn for fn in norm_fns)


def infer_formulation_type(analyzed_ingredients):
    """Infer whether analyzed ingredients represent a cleanser, sunscreen, or leave-on product."""
    if not analyzed_ingredients:
        return None, False

    has_cleansing_surfactant = False
    has_uv_filter = False
    for item in analyzed_ingredients:
        names = [item.get("matched_name"), item.get("input")]
        functions = item.get("functions") or []
        if is_cleansing_surfactant_ingredient(names, functions):
            has_cleansing_surfactant = True
        if is_uv_filter_ingredient(names, functions):
            has_uv_filter = True

    if has_cleansing_surfactant:
        return "Cleanser", True
    if has_uv_filter:
        return "Sunscreen", False
    return None, False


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

def get_product_ingredient_list(product):
    """Return ordered normalized ingredient names for a product."""
    ingredients = product.get("ingredients") or []
    ordered = []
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
            ordered.append(INGREDIENT_ALIASES.get(name, name))
    return ordered


def get_product_ingredients(product):
    """Support sample and real database product formats."""
    ordered = get_product_ingredient_list(product)
    expanded = set(ordered)
    for name in ordered:
        if name in INGREDIENT_ALIASES:
            expanded.add(INGREDIENT_ALIASES[name])
    return expanded


# ==========================================
# ALLERGY MATCHING
# ==========================================

def find_allergy_conflicts(
    product_ingredients,
    allergies,
    metadata_index=None,
    conflict_cache=None,
):
    """Detect direct, alias, and hidden component-level allergy conflicts in a product's ingredients."""
    if not allergies or not product_ingredients:
        return set()

    if metadata_index is None:
        metadata_index = load_default_ingredient_metadata()

    allergy_terms = [normalize_token(a) for a in allergies if normalize_token(a)]
    conflicts = set()

    for ing_name in product_ingredients:
        norm_ing = normalize_token(ing_name)
        if not norm_ing:
            continue
        if conflict_cache is not None and norm_ing in conflict_cache:
            if conflict_cache[norm_ing]:
                conflicts.add(ing_name)
            continue

        ing_record = metadata_index.get(norm_ing) or {
            "name": ing_name,
            "aliases": [],
            "functions": [],
            "avoid_tags": [],
        }
        matched_terms, _ = match_user_terms_against_ingredient(allergy_terms, ing_record)
        has_conflict = bool(matched_terms)
        if conflict_cache is not None:
            conflict_cache[norm_ing] = has_conflict
        if has_conflict:
            conflicts.add(ing_name)

    return conflicts


# ==========================================
# GET CLEANED PRODUCT CATEGORY
# ==========================================

def get_product_category(product):

    category = product.get("normalized_category")

    if category:
        return category

    return "Unknown"


def _get_prepared_product_fields(product):
    """Return cached normalized ingredient/category structures for fast recommendation scoring."""
    cached = product.get("_prepared_rec")
    if cached is not None:
        return cached

    ordered = get_product_ingredient_list(product)
    ing_set = frozenset(ordered)
    top_set = frozenset(ordered[:10])
    non_water = ing_set - {"aqua", "water"}
    category = get_product_category(product)
    norm_category = normalize(category)
    prepared = {
        "category": category,
        "norm_category": norm_category,
        "ordered": ordered,
        "ing_set": ing_set,
        "top_set": top_set,
        "non_water": non_water,
        "skin_types": frozenset(
            normalize(value) for value in (product.get("skin_types") or [])
        ),
        "concerns": frozenset(
            normalize(value) for value in (product.get("concerns") or [])
        ),
        "name_l": normalize(product.get("name", "")),
    }
    product["_prepared_rec"] = prepared
    return prepared


def prepare_recommendation_catalog(products):
    """Precompute normalized fields across all catalog products at server startup."""
    for product in products or []:
        _get_prepared_product_fields(product)
    return products


# ==========================================
# PRODUCT RECOMMENDATION
# ==========================================

def recommend_products(
    skin_profile,
    analyzed_ingredients=None,
    products=None,
    top_n=3,
    ingredient_database=None,
    metadata_index=None,
):

    if analyzed_ingredients is None:
        analyzed_ingredients = []

    if products is None:
        from .recommendation_data import SAMPLE_PRODUCTS
        products = SAMPLE_PRODUCTS

    if metadata_index is None:
        metadata_index = (
            build_ingredient_metadata_index(ingredient_database)
            if ingredient_database is not None
            else load_default_ingredient_metadata()
        )

    # ======================================
    # USER ALLERGIES
    # ======================================

    allergies = {
        normalize(value)
        for value in skin_profile.get("allergies", [])
        if normalize(value)
    }

    fragrance_free = bool(skin_profile.get("fragrance_free", False))
    if fragrance_free:
        allergies = allergies | {"fragrance"}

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
    detected_harmful_categories = set()

    for item in analyzed_ingredients:

        matched_name = normalize(item.get("matched_name") or item.get("input"))

        if not matched_name:
            continue

        if item.get("allergy_conflict") is True:
            detected_allergies.add(matched_name)

        if item.get("avoid_list_conflict") is True:
            detected_avoid.add(matched_name)

        if item.get("harmful_substance") is True:
            detected_harmful_categories.update(item.get("harmful_categories") or [])
        else:
            harm_check = detect_harmful_substances(matched_name)
            if harm_check["is_harmful"]:
                detected_harmful_categories.update(harm_check["categories"])

    blocked_harmful_categories = HIGH_RISK_HARMFUL_CATEGORIES | detected_harmful_categories
    has_harmful_in_current = bool(detected_harmful_categories)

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
    include_all_cosmetics = selected_category in {"all cosmetics", "all products"}
    if selected_category in {"not specified", "other", "all", "any", "any category", "all cosmetics", "all products", ""}:
        selected_category = ""

    inferred_category, is_rinse_off_cleanser = infer_formulation_type(
        analyzed_ingredients
    )
    if not selected_category and not include_all_cosmetics and inferred_category:
        selected_category = normalize(inferred_category)
    exclude_cleansers = (
        bool(analyzed_ingredients)
        and not selected_category
        and not include_all_cosmetics
        and not is_rinse_off_cleanser
    )

    analyzed_safe_actives = set()
    analyzed_active_families = {}
    analyzed_non_water = set()
    for item in analyzed_ingredients:
        matched_or_input = normalize(item.get("matched_name") or item.get("input"))
        if matched_or_input:
            aliased = INGREDIENT_ALIASES.get(matched_or_input, matched_or_input)
            if aliased not in {"aqua", "water"}:
                analyzed_non_water.add(aliased)
        if item.get("allergy_conflict") or item.get("avoid_list_conflict") or item.get("harmful_substance"):
            continue
        if not matched_or_input:
            continue
        if matched_or_input in ACTIVE_FAMILY_MAP:
            analyzed_active_families[ACTIVE_FAMILY_MAP[matched_or_input]] = matched_or_input
        matched_name = normalize(item.get("matched_name"))
        if not matched_name or item.get("manual_review"):
            continue
        if matched_name in BASE_FILLER_INGREDIENTS or matched_name == "glycerin":
            continue
        item_fns = {normalize(fn) for fn in (item.get("functions") or []) if normalize(fn)}
        if item_fns and item_fns.issubset(HELPER_ONLY_FUNCTIONS):
            continue
        analyzed_safe_actives.add(matched_name)
    is_sensitive_profile = (
        bool(skin_profile.get("sensitive"))
        or skin_type == "sensitive"
        or bool(concerns & {"sensitivity", "sensitive skin", "redness"})
    )
    is_oily_acne_profile = (
        skin_type in {"oily", "combination", "acne-prone"}
        or bool(concerns & {"acne", "oiliness"})
    )
    is_dry_profile = (
        skin_type == "dry"
        or bool(concerns & {"dryness", "dehydration"})
    )

    preferred_categories_input = {
        normalize(value)
        for value in skin_profile.get("preferred_categories", [])
        if normalize(value)
    }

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

    allergy_conflict_cache = {}
    avoid_conflict_cache = {}
    harmful_cache = {}
    safety_meta_cache = {}
    results = []

    # ======================================
    # PROCESS PRODUCTS
    # ======================================

    for product in products:

        prepared = _get_prepared_product_fields(product)
        product_category = prepared["category"]
        normalized_product_category = prepared["norm_category"]

        # Strict category filter when user explicitly selects or formulation infers a category
        if selected_category and normalized_product_category != selected_category:
            continue

        # Exclude non-facial categories (Body Care, Lip Care, Makeup, Other, etc.) when browsing facial skincare
        if (
            not selected_category
            and not include_all_cosmetics
            and normalized_product_category not in FACIAL_SKINCARE_CATEGORIES
            and product_category != "Unknown"
        ):
            continue

        # Never recommend rinse-off cleansers when analyzing a leave-on product without a category
        if exclude_cleansers and normalized_product_category in {"cleanser", "exfoliator"}:
            continue

        if (
            not selected_category
            and preferred_categories_input
            and normalized_product_category not in preferred_categories_input
        ):
            continue

        product_price = product.get("price")
        if max_budget is not None:
            if not isinstance(product_price, (int, float)) or product_price > max_budget:
                continue

        ordered_ingredients = prepared["ordered"]
        product_ingredients = prepared["ing_set"]
        top_ingredients = prepared["top_set"]

        # ==================================
        # ALLERGY & AVOID-LIST CHECKING (INCLUDING HIDDEN COMPONENTS)
        # ==================================

        allergy_conflicts = find_allergy_conflicts(
            product_ingredients,
            allergies | detected_allergies,
            metadata_index=metadata_index,
            conflict_cache=allergy_conflict_cache,
        )

        avoid_conflicts = find_allergy_conflicts(
            product_ingredients,
            expanded_blocked,
            metadata_index=metadata_index,
            conflict_cache=avoid_conflict_cache,
        )

        # Exclude products with known conflicts
        if allergy_conflicts or avoid_conflicts:
            continue

        # Exclude products containing harmful substances found in current product or high-risk toxins
        has_blocked_harmful = False
        for ing_name in ordered_ingredients:
            harm_cats = harmful_cache.get(ing_name)
            if harm_cats is None:
                harm_info = detect_harmful_substances(
                    metadata_index.get(normalize_token(ing_name)) or ing_name
                )
                harm_cats = frozenset(harm_info["categories"])
                harmful_cache[ing_name] = harm_cats
            if harm_cats & blocked_harmful_categories:
                has_blocked_harmful = True
                break
        if has_blocked_harmful:
            continue

        score = 0
        reasons = []
        warnings = []

        if has_harmful_in_current:
            score += 20
            reasons.append(
                "Safer alternative: free of "
                + ", ".join(sorted(detected_harmful_categories)[:3])
            )
        elif detected_allergies or detected_avoid:
            reasons.append("Free of conflicting ingredients from current product")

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

        product_skin_types = prepared["skin_types"]

        if skin_type and skin_type in product_skin_types:
            # Give a stronger boost when a product is specifically targeted rather than tagged for all 5 skin types
            score += 10 if len(product_skin_types) <= 3 else 5
            reasons.append(f"Suitable for {skin_type} skin")

        # ==================================
        # SKIN CONCERN MATCHING
        # ==================================

        product_concerns = prepared["concerns"]

        matching_concerns = concerns & product_concerns

        if matching_concerns:

            score += 15 * len(matching_concerns)

            reasons.append(
                "Matches concerns: "
                + ", ".join(sorted(matching_concerns))
            )

        # ==================================
        # HERO ACTIVE & INGREDIENT SIMILARITY
        # ==================================

        direct_actives = product_ingredients & analyzed_safe_actives
        product_families = {
            ACTIVE_FAMILY_MAP[ing]: ing
            for ing in product_ingredients
            if ing in ACTIVE_FAMILY_MAP
        }
        family_matches = {
            product_families[fam]
            for fam in (set(analyzed_active_families) & set(product_families))
        }
        all_matched_actives = sorted(direct_actives | family_matches)[:4]

        if all_matched_actives:
            active_points = sum(
                14 if ing in top_ingredients else 8
                for ing in all_matched_actives
            )
            score += active_points
            reasons.append(
                "Shares key actives: " + ", ".join(all_matched_actives)
            )

        ingredient_similarity = 0
        shared_formula = set()
        if len(analyzed_non_water) >= 2:
            prod_non_water = prepared["non_water"]
            shared_formula = prod_non_water & analyzed_non_water
            if len(shared_formula) >= 2:
                union_len = len(prod_non_water | analyzed_non_water)
                jaccard = len(shared_formula) / union_len if union_len else 0.0
                coverage = len(shared_formula) / len(analyzed_non_water)
                ingredient_similarity = min(
                    100,
                    round((0.65 * jaccard + 0.35 * coverage) * 100),
                )
                if ingredient_similarity >= 20:
                    score += min(25, round(ingredient_similarity * 0.25))
                    reasons.append(
                        f"Similar ingredients ({ingredient_similarity}% formula match)"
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
            ranked_concern_ings = sorted(
                matching_concern_ingredients,
                key=lambda ing: (0 if ing in top_ingredients else 1, ing),
            )[:4]
            concern_points = sum(
                12 if ing in top_ingredients else 8
                for ing in ranked_concern_ings
            )
            score += concern_points
            reasons.append(
                "Targets selected concerns with: "
                + ", ".join(ranked_concern_ings)
            )

        # ==================================
        # PRODUCT NAME & FORMULATION RELEVANCE
        # ==================================

        name_l = prepared["name_l"]
        name_hits = []
        for concern in concerns:
            for kw in CONCERN_NAME_KEYWORDS.get(concern, ()):
                if kw in name_l:
                    name_hits.append(kw)
                    break
        for active in sorted(analyzed_safe_actives):
            if len(active) >= 5 and active in name_l and active not in name_hits:
                name_hits.append(active)
        if name_hits:
            score += min(12, 6 * len(dict.fromkeys(name_hits)))
            reasons.append(
                "Formulated for " + ", ".join(list(dict.fromkeys(name_hits))[:3])
            )

        # ==================================
        # HELPFUL INGREDIENT MATCHING
        # ==================================

        matching_helpful = (
            product_ingredients & HELPFUL_INGREDIENTS
        ) - set(all_matched_actives) - matching_concern_ingredients

        if matching_helpful:
            score += 3 * len(matching_helpful)
            reasons.append(
                "Contains: " + ", ".join(sorted(matching_helpful))
            )

        # ==================================
        # PROFILE SAFETY & QUALITY ADJUSTMENTS
        # ==================================

        has_drying_alcohol = False
        has_fragrance_component = False
        has_high_comedogenic_top = False
        for ing_name in ordered_ingredients:
            flags = safety_meta_cache.get(ing_name)
            if flags is None:
                rec = metadata_index.get(normalize_token(ing_name))
                if not rec:
                    flags = (False, False, False)
                else:
                    comedogenic = rec.get("comedogenic")
                    flags = (
                        str(rec.get("alcohol_type") or "").strip().lower() == "drying",
                        rec.get("fragrance") == 1 or rec.get("eu_allergen") == 1,
                        isinstance(comedogenic, (int, float)) and comedogenic >= 3,
                    )
                safety_meta_cache[ing_name] = flags

            is_dry_alc, is_frag, is_high_com = flags
            if is_dry_alc:
                has_drying_alcohol = True
            if is_frag:
                has_fragrance_component = True
            if is_high_com and ing_name in top_ingredients:
                has_high_comedogenic_top = True

        if has_drying_alcohol and (is_sensitive_profile or is_dry_profile):
            score -= 20
            warnings.append("Contains drying alcohol, which may irritate dry or sensitive skin")
        if has_fragrance_component and is_sensitive_profile:
            score -= 15
            warnings.append("Contains fragrance or aromatic allergens for sensitive skin")
        if has_high_comedogenic_top and is_oily_acne_profile:
            score -= 15
            warnings.append("Contains higher-comedogenic ingredients in primary formula")

        if 0 < len(ordered_ingredients) < 4:
            score -= 15
            warnings.append("Limited ingredient list")

        if selected_category in {"serum", "moisturizer", "cleanser", "sunscreen", "toner"} and any(
            kit_word in f" {name_l} " for kit_word in (" duo", " kit", " set", " system")
        ):
            score -= 12

        rating = product.get("rating")
        if isinstance(rating, (int, float)) and rating > 0:
            score += min(5, round(rating))

        if product.get("image_url") and score > 0:
            score += 15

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

            "price_usd": product.get("price_usd"),

            "price_source": product.get("price_source"),

            "rating": product.get("rating"),

            "score": score,

            "ingredient_similarity": ingredient_similarity,

            "shared_ingredients": sorted(shared_formula)[:8],

            "reasons": reasons,

            "is_safer_alternative": bool(has_harmful_in_current or detected_allergies or detected_avoid),

            "replaced_harmful_substances": sorted(detected_harmful_categories),

            "warnings": warnings,

            "ingredients": sorted(product_ingredients),

            "image_url": product.get("image_url"),

            "product_url": product.get("url"),

            "source": product.get("source"),
        })

    # ======================================
    # SORT RECOMMENDATIONS
    # ======================================

    results.sort(
        key=lambda item: (item["score"], 1 if item.get("image_url") else 0),
        reverse=True
    )

    return results[:top_n]
