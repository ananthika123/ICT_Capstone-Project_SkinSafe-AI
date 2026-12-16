import json
import re
from functools import lru_cache
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent.parent
REFERENCE_PATH = BASE_DIR / "data" / "fragrance_reference.json"
MATCHING_INGREDIENTS_PATH = BASE_DIR / "data" / "matching_ingredients.json"

with open(REFERENCE_PATH, "r", encoding="utf-8") as _ref_file:
    FRAGRANCE_REFERENCE = json.load(_ref_file)


def normalize_token(value):
    """Normalize ingredient/allergy text for consistent matching."""
    cleaned = re.sub(r"[-_/(),;]+", " ", str(value or "").lower())
    return " ".join(cleaned.split())


GENERAL_FRAGRANCE_TERMS = {
    normalize_token(term)
    for term in FRAGRANCE_REFERENCE.get("general_fragrance_declarations", [])
    if normalize_token(term)
} | {
    "fragrance",
    "parfum",
    "perfume",
    "scent",
    "aroma",
    "fragrance allergen",
    "fragrance allergens",
    "essential oil",
    "essential oils",
}

FRAGRANCE_USER_TERMS = {
    "fragrance",
    "parfum",
    "perfume",
    "scent",
    "aroma",
    "fragrance parfum",
    "parfum fragrance",
    "perfume fragrance",
    "essential oil",
    "essential oils",
    "fragrance allergen",
    "fragrance allergens",
}

EU_FRAGRANCE_ALLERGENS = {
    normalize_token(term)
    for term in FRAGRANCE_REFERENCE.get("fragrance_allergen_candidates", [])
    if normalize_token(term)
} | {
    "d limonene",
    "linalyl acetate",
    "benzyl cinnamate",
    "cinnamyl alcohol",
    "anise alcohol",
    "amylcinnamyl alcohol",
    "evernia prunastri",
    "evernia furfuracea",
    "oakmoss",
    "treemoss",
    "methyl 2 octynoate",
    "hydroxyisohexyl 3 cyclohexene carboxaldehyde",
    "lyral",
    "lilial",
    "menthol",
    "camphor",
    "eucalyptol",
}

ESSENTIAL_OIL_REVIEW_NAMES = {
    normalize_token(term)
    for term in FRAGRANCE_REFERENCE.get("essential_oils_for_review", [])
    if normalize_token(term)
}

# Botanical sources that naturally carry volatile perfume/fragrance allergens.
BOTANICAL_COMPONENT_RULES = [
    (
        "lavender",
        ("lavender", "lavandula", "lavandin", "lavandulyl"),
        {"fragrance", "parfum", "perfume", "essential oil", "linalool", "linalyl acetate", "limonene", "geraniol", "coumarin"},
    ),
    (
        "bergamot",
        ("bergamot", "citrus aurantium bergamia", "citrus bergamia"),
        {"fragrance", "parfum", "perfume", "essential oil", "limonene", "linalool", "citral", "geraniol"},
    ),
    (
        "citrus / lemon / orange / lime / grapefruit",
        (
            "citrus limon", "lemon oil", "lemon peel", "lemon essential oil",
            "citrus sinensis", "citrus aurantium", "orange oil", "orange peel",
            "orange essential oil", "neroli", "petitgrain", "citrus paradisi",
            "grapefruit oil", "grapefruit peel", "lime oil", "citrus aurantifolia",
            "mandarin", "tangerine", "citrus reticulata", "citrus nobilis",
            "lemongrass", "citronella", "cymbopogon",
        ),
        {"fragrance", "parfum", "perfume", "essential oil", "limonene", "citral", "linalool", "geraniol", "citronellol"},
    ),
    (
        "tea tree",
        ("tea tree", "melaleuca alternifolia"),
        {"fragrance", "parfum", "perfume", "essential oil", "limonene", "linalool"},
    ),
    (
        "mint / peppermint / spearmint",
        ("peppermint", "spearmint", "mentha piperita", "mentha spicata", "mentha arvensis"),
        {"fragrance", "parfum", "perfume", "essential oil", "menthol", "limonene", "linalool"},
    ),
    (
        "rose / geranium",
        (
            "rose oil", "rose flower oil", "rosa damascena flower oil",
            "rosa centifolia flower oil", "rose water", "rosewater",
            "geranium", "pelargonium graveolens",
        ),
        {"fragrance", "parfum", "perfume", "essential oil", "citronellol", "geraniol", "linalool", "eugenol"},
    ),
    (
        "ylang ylang / jasmine",
        ("ylang ylang", "cananga odorata", "jasmine oil", "jasminum officinale oil", "jasminum sambac"),
        {"fragrance", "parfum", "perfume", "essential oil", "linalool", "geraniol", "benzyl benzoate", "benzyl alcohol", "benzyl salicylate", "eugenol", "farnesol"},
    ),
    (
        "aromatic spice / herbal oil",
        (
            "eucalyptus", "rosemary oil", "rosemary leaf oil", "rosmarinus officinalis oil",
            "rosmarinus officinalis leaf oil", "clove oil", "eugenia caryophyllus",
            "cinnamon", "cinnamomum", "frankincense", "boswellia",
            "sandalwood", "santalum", "patchouli", "pogostemon",
            "cedarwood", "juniper", "pine oil", "thyme oil", "basil oil",
            "sage oil", "anthemis nobilis flower oil", "chamomile oil",
        ),
        {"fragrance", "parfum", "perfume", "essential oil", "limonene", "linalool", "eugenol", "cinnamal", "camphor", "eucalyptol"},
    ),
]

NON_FRAGRANCE_PRIMARY_FUNCTIONS = {
    "humectant",
    "emollient",
    "skin conditioning",
    "skin conditioning - emollient",
    "skin conditioning - occlusive",
    "skin conditioning - miscellaneous",
    "skin protecting",
    "solvent",
    "solvent / vehicle",
    "solvent/vehicle",
    "antioxidant",
    "buffering",
    "viscosity controlling",
    "emulsion stabilising",
    "gel forming",
    "binding",
    "film forming",
    "chelating",
    "opacifying",
    "preservative",
    "uv filter",
    "bha exfoliant",
    "keratolytic",
    "surfactant - emulsifying",
    "refatting",
    "bleaching",
}

DRYING_ALCOHOL_TERMS = {
    "alcohol denat",
    "denatured alcohol",
    "sd alcohol",
    "sd alcohol 40",
    "sd alcohol 40 b",
    "ethanol",
    "ethyl alcohol",
    "isopropyl alcohol",
    "methanol",
    "alcohol",
}

FATTY_ALCOHOL_TERMS = {
    "cetyl alcohol",
    "cetearyl alcohol",
    "stearyl alcohol",
    "behenyl alcohol",
    "arachidyl alcohol",
    "oleyl alcohol",
    "batyl alcohol",
    "myristyl alcohol",
    "lauryl alcohol",
    "isostearyl alcohol",
    "octyldodecanol",
    "benzyl alcohol",
}

SULFATE_TERMS = {
    "sodium lauryl sulfate",
    "sodium laureth sulfate",
    "ammonium lauryl sulfate",
    "ammonium laureth sulfate",
    "sodium coco sulfate",
    "sodium c14 16 olefin sulfonate",
    "tea lauryl sulfate",
    "sodium myreth sulfate",
}

SALICYLATE_TERMS = {
    "salicylic acid",
    "betaine salicylate",
    "benzyl salicylate",
    "ethylhexyl salicylate",
    "homosalate",
    "octisalate",
    "methyl salicylate",
    "salix alba",
    "willow bark",
}

RETINOID_TERMS = {
    "retinol",
    "retinal",
    "retinaldehyde",
    "retinyl palmitate",
    "retinyl acetate",
    "retinyl propionate",
    "hydroxypinacolone retinoate",
    "tretinoin",
    "adapalene",
}

# Harmful or restricted cosmetic substances and their chemical classes.
HARMFUL_SUBSTANCE_RULES = [
    (
        "Formaldehyde / Formaldehyde Releaser",
        "high",
        "Formaldehyde or formaldehyde-releasing preservative (linked to skin sensitization and irritation)",
        (
            "formaldehyde", "formalin", "methylene glycol",
            "dmdm hydantoin", "imidazolidinyl urea", "diazolidinyl urea",
            "quaternium 15", "bronopol", "2 bromo 2 nitropropane 1 3 diol",
            "sodium hydroxymethylglycinate",
        ),
    ),
    (
        "Hydroquinone / Mercury",
        "high",
        "Restricted skin-bleaching or heavy-metal agent (hydroquinone/mercury)",
        ("hydroquinone", "mercury", "calomel", "thimerosal", "mercuric", "mercurous"),
    ),
    (
        "Triclosan / Triclocarban",
        "high",
        "Antimicrobial agent flagged for endocrine and microbiome concerns",
        ("triclosan", "triclocarban"),
    ),
    (
        "Isothiazolinone Preservative",
        "high",
        "Potent contact-allergy preservative (MI/MCI)",
        ("methylisothiazolinone", "methylchloroisothiazolinone"),
    ),
    (
        "Phthalates",
        "high",
        "Plasticizer/fragrance carrier linked to endocrine concerns",
        ("dibutyl phthalate", "diethyl phthalate", "dimethyl phthalate", "benzyl butyl phthalate", "phthalate"),
    ),
    (
        "Restricted Fragrance Sensitizer",
        "high",
        "EU-prohibited/restricted fragrance sensitizer (Lilial/Lyral)",
        ("lilial", "butylphenyl methylpropional", "lyral", "hydroxyisohexyl 3 cyclohexene carboxaldehyde"),
    ),
    (
        "Coal Tar / Toluene / PFAS",
        "high",
        "Industrial solvent, coal tar derivative, or persistent fluorochemical",
        ("coal tar", "aminophenol", "toluene", "ptfe", "perfluorooctanoic"),
    ),
    (
        "Parabens",
        "moderate",
        "Paraben preservative (potential endocrine concern; paraben-free alternatives available)",
        ("methylparaben", "ethylparaben", "propylparaben", "butylparaben", "isobutylparaben", "isopropylparaben", "paraben"),
    ),
    (
        "BHA / BHT",
        "moderate",
        "Synthetic antioxidant preservative (BHA/BHT) linked to irritation or hormone concern",
        ("butylated hydroxyanisole", "butylated hydroxytoluene"),
    ),
    (
        "Oxybenzone / Octinoxate",
        "moderate",
        "Chemical UV filter flagged for endocrine and coral-reef concerns",
        ("oxybenzone", "benzophenone 3", "octinoxate", "ethylhexyl methoxycinnamate"),
    ),
    (
        "Harsh Sulfates",
        "moderate",
        "Harsh cleansing surfactant (SLS/ALS) that can strip the skin barrier",
        ("sodium lauryl sulfate", "ammonium lauryl sulfate", "tea lauryl sulfate"),
    ),
]

HIGH_RISK_HARMFUL_CATEGORIES = {
    category
    for category, severity, _, _ in HARMFUL_SUBSTANCE_RULES
    if severity == "high"
}


def _contains_phrase(text, phrase):
    if not text or not phrase or phrase not in text:
        return False
    return bool(re.search(rf"(?<![a-z0-9]){re.escape(phrase)}(?![a-z0-9])", text))


def _has_pure_fragrance_function(functions):
    """Return True when CosIng/CureSkin functions indicate an actual fragrance/perfuming role rather than a multi-purpose humectant/active."""
    fns_raw = [str(fn or "").strip().lower() for fn in (functions or []) if str(fn or "").strip()]
    if not fns_raw:
        return False

    # Explicit CureSkin compound labels like "Fragrance/essential oil", "Fragrance / aromatic additive", "Fragrance/masking agent"
    if any(fn.startswith("fragrance/") or fn.startswith("fragrance /") for fn in fns_raw):
        return True

    # Purely perfuming / fragrance CosIng entries (excludes Glycerin, Salicylic Acid, Tocopherol, etc.)
    has_fragrance_fn = any(fn in {"fragrance", "perfuming", "aroma"} for fn in fns_raw)
    if not has_fragrance_fn:
        return False

    has_primary_non_fragrance = any(
        fn in NON_FRAGRANCE_PRIMARY_FUNCTIONS
        or any(role in fn for role in ("humectant", "emollient", "antioxidant", "bha exfoliant", "keratolytic", "retinoid", "barrier-repair"))
        for fn in fns_raw
    )
    return not has_primary_non_fragrance


def extract_ingredient_components(ingredient):
    """
    Determine direct identifiers, hidden allergic components, and human-readable reasons
    for an ingredient dict (from matching_ingredients.json or raw input).
    """
    cached = ingredient.get("_cached_components")
    if cached is not None:
        return cached

    raw_names = [ingredient.get("name")] + list(ingredient.get("aliases") or [])
    normalized_names = [normalize_token(n) for n in raw_names if normalize_token(n)]
    functions = ingredient.get("functions") or []
    avoid_tags = {normalize_token(t) for t in (ingredient.get("avoid_tags") or []) if normalize_token(t)}

    components = set(avoid_tags)
    reasons = []

    is_explicit_fragrance = any(
        name in GENERAL_FRAGRANCE_TERMS or _contains_phrase(name, "fragrance") or _contains_phrase(name, "parfum") or _contains_phrase(name, "perfume")
        for name in normalized_names
    )
    is_eu_allergen = (
        ingredient.get("eu_allergen") == 1
        or any(name in EU_FRAGRANCE_ALLERGENS or any(_contains_phrase(name, al) for al in EU_FRAGRANCE_ALLERGENS) for name in normalized_names)
    )
    is_essential_oil = any(
        "essential oil" in name or name in ESSENTIAL_OIL_REVIEW_NAMES
        for name in normalized_names
    )
    is_flagged_fragrance = ingredient.get("fragrance") == 1 or _has_pure_fragrance_function(functions)

    if is_explicit_fragrance or is_flagged_fragrance or is_essential_oil or is_eu_allergen:
        components.update({"fragrance", "parfum", "perfume"})
        if is_essential_oil:
            components.add("essential oil")
        if is_eu_allergen:
            components.update({"allergen", "fragrance allergen"})
            matched_eu = [
                al for al in sorted(EU_FRAGRANCE_ALLERGENS)
                if any(name == al or _contains_phrase(name, al) for name in normalized_names)
            ]
            if matched_eu:
                components.update(matched_eu)
                reasons.append(f"Recognized fragrance allergen ({', '.join(matched_eu)})")
            else:
                reasons.append("Recognized EU fragrance allergen")
        elif is_essential_oil:
            reasons.append("Essential oil containing volatile fragrance/perfume compounds")
        elif is_flagged_fragrance and not is_explicit_fragrance:
            reasons.append("Contains fragrance/perfuming components")

    # Botanical hidden components (e.g., lavender -> perfume/fragrance + linalool + limonene)
    for label, keywords, hidden_set in BOTANICAL_COMPONENT_RULES:
        if any(_contains_phrase(name, kw) for name in normalized_names for kw in keywords):
            components.update(hidden_set)
            # Avoid duplicating essential oil note if already specific
            reasons.append(
                f"Botanical ({label}) naturally contains perfume/fragrance components (e.g., {', '.join(sorted(hidden_set - {'fragrance', 'parfum', 'perfume', 'essential oil'})[:3])})"
            )

    # Drying alcohol check (avoid false-positive on fatty alcohols)
    alcohol_type = str(ingredient.get("alcohol_type") or "").strip().lower()
    is_fatty_alcohol = any(name in FATTY_ALCOHOL_TERMS for name in normalized_names)
    if alcohol_type == "drying" or (
        not is_fatty_alcohol
        and any(name in DRYING_ALCOHOL_TERMS or _contains_phrase(name, "alcohol denat") or _contains_phrase(name, "sd alcohol") for name in normalized_names)
    ):
        components.update({"alcohol", "drying alcohol", "ethanol"})
        reasons.append("Drying alcohol")

    # Sulfates
    if any(name in SULFATE_TERMS or any(_contains_phrase(name, s) for s in SULFATE_TERMS) for name in normalized_names):
        components.update({"sulfate", "sulfates", "sls", "sles"})
        reasons.append("Sulfate cleansing agent")

    # Parabens
    if any("paraben" in name and re.search(r"\b[a-z]*paraben\b", name) for name in normalized_names):
        components.update({"paraben", "parabens"})
        reasons.append("Paraben preservative")

    # Silicones
    if any(
        name in {"dimethicone", "cyclopentasiloxane", "cyclohexasiloxane", "cyclomethicone", "amodimethicone", "phenyl trimethicone", "dimethiconol"}
        or "silicone" in str(fn).lower()
        for name in normalized_names
        for fn in (functions or [""])
    ):
        components.update({"silicone", "silicones"})
        reasons.append("Silicone ingredient")

    # Salicylates
    if any(name in SALICYLATE_TERMS or any(_contains_phrase(name, s) for s in SALICYLATE_TERMS) for name in normalized_names):
        components.update({"salicylate", "salicylates", "bha"})
        reasons.append("Salicylate compound")

    # Retinoids
    if any(name in RETINOID_TERMS for name in normalized_names):
        components.update({"retinoid", "retinoids", "vitamin a", "retinol"})
        reasons.append("Retinoid / Vitamin A derivative")

    # Deduplicate reasons while preserving order
    unique_reasons = list(dict.fromkeys(reasons))
    return {
        "normalized_names": normalized_names,
        "components": components,
        "reasons": unique_reasons,
    }


def match_user_terms_against_ingredient(user_terms, ingredient):
    """
    Match a list/set of user allergy or avoid-list strings against an ingredient,
    checking direct names, aliases, word-boundary sub-names, and hidden chemical components.
    """
    cleaned_terms = [normalize_token(t) for t in (user_terms or []) if normalize_token(t)]
    if not cleaned_terms:
        return [], []

    info = extract_ingredient_components(ingredient)
    names = info["normalized_names"]
    components = info["components"]

    matched_terms = []
    explanations = []

    is_fatty_alcohol = any(name in FATTY_ALCOHOL_TERMS for name in names)

    for term in cleaned_terms:
        if term == "alcohol" and is_fatty_alcohol and "alcohol" not in components:
            continue
        direct_hit = any(
            term == name or (len(term) >= 4 and _contains_phrase(name, term))
            for name in names
        )
        component_hit = term in components
        if not component_hit and term in FRAGRANCE_USER_TERMS:
            component_hit = bool(components & {"fragrance", "parfum", "perfume"})

        if direct_hit or component_hit:
            matched_terms.append(term)
            if direct_hit and not info["reasons"]:
                explanations.append(f"Directly matches '{term}'")
            elif info["reasons"]:
                explanations.append(f"Linked to '{term}': {'; '.join(info['reasons'])}")
            else:
                explanations.append(f"Contains '{term}' component")

    return list(dict.fromkeys(matched_terms)), list(dict.fromkeys(explanations))


def detect_harmful_substances(ingredient):
    """Identify harmful or restricted cosmetic substances in an ingredient record."""
    if isinstance(ingredient, dict):
        cached = ingredient.get("_cached_harmful")
        if cached is not None:
            return cached
        raw_names = [ingredient.get("name")] + list(ingredient.get("aliases") or [])
    else:
        raw_names = [str(ingredient or "")]

    normalized_names = [normalize_token(n) for n in raw_names if normalize_token(n)]
    categories = []
    reasons = []
    matched_terms = set()
    has_high_risk = False

    for category, severity, explanation, keywords in HARMFUL_SUBSTANCE_RULES:
        hit = False
        for name in normalized_names:
            for kw in keywords:
                if name == kw or _contains_phrase(name, kw):
                    hit = True
                    matched_terms.add(kw)
        if not hit and category == "Parabens":
            if any("paraben" in name and re.search(r"\b[a-z]*paraben\b", name) for name in normalized_names):
                hit = True
                matched_terms.add("paraben")
        if not hit and category == "BHA / BHT":
            if any(name in {"bha", "bht"} for name in normalized_names):
                hit = True
                matched_terms.update(name for name in normalized_names if name in {"bha", "bht"})

        if hit:
            categories.append(category)
            reasons.append(f"{category}: {explanation}")
            if severity == "high":
                has_high_risk = True

    result = {
        "is_harmful": bool(categories),
        "has_high_risk": has_high_risk,
        "categories": list(dict.fromkeys(categories)),
        "terms": matched_terms,
        "reasons": list(dict.fromkeys(reasons)),
    }
    if isinstance(ingredient, dict):
        ingredient["_cached_harmful"] = result
    return result


@lru_cache(maxsize=1)
def load_default_ingredient_metadata():
    """Load compact ingredient safety metadata keyed by normalized name/alias."""
    if not MATCHING_INGREDIENTS_PATH.exists():
        return {}
    with open(MATCHING_INGREDIENTS_PATH, "r", encoding="utf-8") as file:
        data = json.load(file)
    return build_ingredient_metadata_index(data)


def build_ingredient_metadata_index(ingredient_database):
    """Build normalized-name lookup for ingredient safety metadata with precomputed components."""
    index = {}
    for item in ingredient_database or []:
        record = {
            "name": item.get("name"),
            "aliases": item.get("aliases") or [],
            "functions": item.get("functions") or [],
            "avoid_tags": item.get("avoid_tags") or [],
            "fragrance": item.get("fragrance"),
            "eu_allergen": item.get("eu_allergen"),
            "alcohol_type": item.get("alcohol_type"),
            "comedogenic": item.get("comedogenic"),
        }
        record["_cached_components"] = extract_ingredient_components(record)
        record["_cached_harmful"] = detect_harmful_substances(record)
        for key in [item.get("name")] + list(item.get("aliases") or []):
            norm_key = normalize_token(key)
            if norm_key and norm_key not in index:
                index[norm_key] = record
    return index
