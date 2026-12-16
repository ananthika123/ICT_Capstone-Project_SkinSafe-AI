from collections import defaultdict

# Map CosIng/CureSkin ingredient function keywords to product-level functional roles.
ROLE_RULES = [
    ("UV / Sun Protection", ("uv absorber", "uv filter", "sunscreen")),
    ("Cleansing & Surfactant", ("surfactant - cleansing", "cleansing", "foaming")),
    ("Exfoliation & Pore Care", ("exfoliant", "keratolytic", "bha exfoliant", "unclogs pores", "anti-sebum", "abrasive")),
    ("Hydration & Humectant", ("humectant", "hydrating", "moisturizing", "moisturizer")),
    ("Barrier Repair & Soothing", ("barrier-repair", "cell-communicating", "soothing", "anti-inflammatory")),
    ("Emollient & Softening", ("emollient", "skin conditioning - emollient", "occlusive")),
    ("Antioxidant & Brightening", ("antioxidant", "brightening", "bleaching")),
    ("Skin Conditioning", ("skin conditioning", "skin protecting", "tonic", "astringent")),
    ("Fragrance / Perfuming", ("perfuming", "fragrance")),
]

FORMULATION_HELPER_ROLES = {
    "Solvent",
    "Buffering",
    "Viscosity controlling",
    "Emulsion stabilising",
    "Surfactant - emulsifying",
    "Chelating",
    "Preservative",
    "Antimicrobial",
    "Film forming",
    "Binding",
    "Opacifying",
}


def _classify_function_role(function_text):
    fn_l = str(function_text or "").strip().lower()
    if not fn_l:
        return None
    for role, keywords in ROLE_RULES:
        if any(keyword in fn_l for keyword in keywords):
            return role
    return None


def summarize_product_functions(analyzed_ingredients):
    """Identify the overall functional role of a product from its CosIng-enriched ingredients."""
    role_ingredients = defaultdict(list)
    helper_ingredients = defaultdict(list)
    matched_count = 0
    with_functions_count = 0

    for item in analyzed_ingredients or []:
        matched_name = item.get("matched_name")
        if not matched_name:
            continue
        matched_count += 1
        functions = item.get("functions") or []
        if functions:
            with_functions_count += 1

        # Skip pure water/solvent when aggregating primary active roles
        is_water = str(matched_name).strip().lower() in {"aqua", "water"}
        is_confirmed_fragrance = (
            item.get("fragrance") == 1 or item.get("eu_allergen") == 1
        )
        assigned_roles = set()
        for fn in functions:
            role = _classify_function_role(fn)
            if role:
                if is_water and role == "Hydration & Humectant":
                    continue
                if role == "Fragrance / Perfuming" and not is_confirmed_fragrance and len(functions) > 1:
                    continue
                assigned_roles.add(role)
            else:
                fn_clean = str(fn).strip()
                if fn_clean in FORMULATION_HELPER_ROLES or any(
                    h.lower() in fn_clean.lower() for h in FORMULATION_HELPER_ROLES
                ):
                    helper_ingredients[fn_clean].append(matched_name)

        for role in assigned_roles:
            if matched_name not in role_ingredients[role]:
                role_ingredients[role].append(matched_name)

    breakdown = [
        {
            "role": role,
            "count": len(names),
            "ingredients": names[:6],
        }
        for role, names in sorted(
            role_ingredients.items(),
            key=lambda pair: (-len(pair[1]), pair[0]),
        )
    ]

    if breakdown:
        primary_function = breakdown[0]["role"]
        secondary_functions = [entry["role"] for entry in breakdown[1:4]]
    elif helper_ingredients:
        top_helper = max(helper_ingredients.items(), key=lambda pair: len(pair[1]))[0]
        primary_function = f"Base / Formulation Support ({top_helper})"
        secondary_functions = []
    else:
        primary_function = "Insufficient function metadata"
        secondary_functions = []

    return {
        "primary_function": primary_function,
        "secondary_functions": secondary_functions,
        "matched_count": matched_count,
        "ingredients_with_functions": with_functions_count,
        "function_breakdown": breakdown,
    }


CATEGORY_BENEFIT_MAP = {
    "Moisturizer": "Hydrates skin and helps lock in moisture",
    "Cleanser": "Removes dirt, oil, and buildup from skin",
    "Serum": "Delivers concentrated active ingredients for targeted skin care",
    "Sunscreen": "Helps protect skin from UV exposure",
    "Toner": "Refreshes and balances skin after cleansing",
    "Exfoliator": "Smooths texture and clears dead surface cells or clogged pores",
    "Eye Cream": "Conditions and hydrates the delicate under-eye area",
    "Face Mask": "Provides targeted intensive care for skin concerns",
    "Hair Care": "Cleanses, conditions, or nourishes hair and scalp",
    "Body Care": "Moisturizes and softens body skin",
    "Bath & Shower": "Cleanses the body during bathing or showering",
    "Deodorant": "Helps control underarm odor and freshness",
    "Oral Care": "Supports daily teeth and oral hygiene",
    "Lip Care": "Softens, conditions, and protects lips from dryness",
    "Hand & Foot Care": "Nourishes and softens dry hands or feet",
    "Makeup": "Provides cosmetic color, coverage, or finish",
    "Fragrance": "Provides lasting scent",
    "Nail Care": "Colors, strengthens, or conditions nails",
    "Shaving": "Softens hair and protects skin during shaving",
    "Baby Care": "Gentle cleansing or care formulated for delicate skin",
}

CONCERN_BENEFIT_MAP = {
    "acne": "Targets acne-prone skin and blemishes",
    "oiliness": "Helps control excess oil and shine",
    "dryness": "Relieves dryness and supports moisture retention",
    "dehydration": "Boosts skin hydration and plumpness",
    "pigmentation": "Helps reduce the look of uneven pigmentation",
    "dark spots": "Targets dark spots for a more even tone",
    "uneven skin tone": "Supports a brighter, more even-looking tone",
    "dull skin": "Helps refresh dull skin and improve radiance",
    "fine lines": "Helps smooth the appearance of fine lines",
    "sensitivity": "Formulated with soothing/gentle support for sensitive skin",
    "sensitive skin": "Supports sensitive skin comfort",
    "redness": "Helps calm visible redness",
    "skin barrier": "Supports and strengthens the skin moisture barrier",
    "sun protection": "Provides UV sun protection",
}

ROLE_BENEFIT_MAP = {
    "UV / Sun Protection": "Provides UV protection",
    "Cleansing & Surfactant": "Helps cleanse away oil and impurities",
    "Exfoliation & Pore Care": "Helps exfoliate and clear pores",
    "Hydration & Humectant": "Draws in and retains moisture",
    "Barrier Repair & Soothing": "Calms skin and supports barrier repair",
    "Emollient & Softening": "Softens and smooths the skin or hair surface",
    "Antioxidant & Brightening": "Provides antioxidant and brightening support",
    "Skin Conditioning": "Conditions and protects skin",
}


def derive_dataset_benefits(
    analyzed_ingredients,
    similar_products=None,
    product_function_summary=None,
):
    """Derive product benefits from matching Open Beauty Facts products and analyzed ingredients."""
    benefits = []

    def _add(text):
        clean = str(text or "").strip()
        if clean and all(existing.lower() != clean.lower() for existing in benefits):
            benefits.append(clean)

    top_matches = [p for p in (similar_products or []) if (p.get("similarity") or 0) >= 25]
    if top_matches:
        lead = top_matches[0]
        cat = lead.get("category")
        if cat in CATEGORY_BENEFIT_MAP:
            _add(
                f"{CATEGORY_BENEFIT_MAP[cat]} (aligned with {lead.get('category')} formulas in Open Beauty Facts)"
            )
        for match in top_matches[:3]:
            for concern in match.get("concerns") or []:
                concern_text = CONCERN_BENEFIT_MAP.get(str(concern).strip().lower())
                if concern_text:
                    _add(concern_text)

    for entry in (product_function_summary or {}).get("function_breakdown") or []:
        role = entry.get("role")
        mapped = ROLE_BENEFIT_MAP.get(role)
        if not mapped:
            continue
        ing_preview = ", ".join((entry.get("ingredients") or [])[:3])
        _add(f"{mapped} ({ing_preview})" if ing_preview else mapped)

    for item in analyzed_ingredients or []:
        for fn in item.get("functions") or []:
            fn_l = str(fn).lower()
            if "hair conditioning" in fn_l:
                _add(f"Conditions and detangles hair ({item.get('matched_name') or item.get('input')})")
            elif "oral care" in fn_l:
                _add(f"Supports oral hygiene ({item.get('matched_name') or item.get('input')})")
            elif "deodorant" in fn_l:
                _add(f"Helps control odor ({item.get('matched_name') or item.get('input')})")

    return benefits[:6]
