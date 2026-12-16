import re

from services.allergen_components import detect_harmful_substances
from services.conflict_checker import check_conflicts
from services.ingredient_analysis import analyze_ingredients
from services.product_function_analyzer import summarize_product_functions


_NORM_PUNCT_RE = re.compile(r"[-_/(),;]+")
_SPLIT_ITEMS_RE = re.compile(r"[,;\n]+")


def _normalize_ing_name(value):
    return " ".join(_NORM_PUNCT_RE.sub(" ", str(value or "").lower()).split())


def _split_profile_items(value):
    if isinstance(value, str):
        return [part.strip() for part in _SPLIT_ITEMS_RE.split(value) if part.strip()]
    if isinstance(value, (list, tuple, set)):
        return [str(part).strip() for part in value if str(part).strip()]
    return []


def _normalize_profile_dict(raw_profile):
    """Normalize frontend or API skin profile payloads for conflict & ingredient checks."""
    src = raw_profile or {}
    sens = str(src.get("sensitivity") or "").strip().lower()
    is_sensitive = bool(src.get("sensitive")) or sens in {"high", "medium", "moderate", "sensitive", "yes"}
    allergies = _split_profile_items(src.get("allergies"))
    avoid = _split_profile_items(
        src.get("avoid_ingredients") or src.get("avoidIngredients") or src.get("avoid_list")
    )
    concerns = _split_profile_items(src.get("concerns") or src.get("skin_concerns"))
    return {
        "skin_type": str(src.get("skin_type") or src.get("skinType") or "normal").strip(),
        "sensitive": is_sensitive,
        "allergies": allergies,
        "avoid_ingredients": avoid,
        "avoid_list": avoid,
        "concerns": concerns,
        "skin_concerns": concerns,
        "fragrance_free": bool(src.get("fragrance_free")),
    }


RETINOID_TERMS = {
    "retinol",
    "retinal",
    "retinaldehyde",
    "retinyl palmitate",
    "retinyl propionate",
    "hydroxypinacolone retinoate",
    "tretinoin",
    "adapalene",
}
BHA_TERMS = {
    "salicylic acid",
    "betaine salicylate",
    "capryloyl salicylic acid",
}
AHA_TERMS = {
    "glycolic acid",
    "lactic acid",
    "mandelic acid",
    "malic acid",
    "tartaric acid",
}
VITAMIN_C_PURE_TERMS = {
    "ascorbic acid",
    "l ascorbic acid",
    "l-ascorbic acid",
    "3 o ethyl ascorbic acid",
    "ethyl ascorbic acid",
}
VITAMIN_C_GENTLE_TERMS = {
    "ascorbyl glucoside",
    "sodium ascorbyl phosphate",
    "magnesium ascorbyl phosphate",
    "tetrahexyldecyl ascorbate",
}
BENZOYL_PEROXIDE_TERMS = {"benzoyl peroxide"}
NIACINAMIDE_TERMS = {"niacinamide", "nicotinamide"}
COPPER_PEPTIDE_TERMS = {"copper tripeptide 1", "copper tripeptide-1", "tripeptide 1"}
UV_FILTER_TERMS = {
    "zinc oxide",
    "titanium dioxide",
    "avobenzone",
    "butyl methoxydibenzoylmethane",
    "octocrylene",
    "homosalate",
    "ethylhexyl methoxycinnamate",
    "ethylhexyl salicylate",
    "ethylhexyl triazone",
    "bis ethylhexyloxyphenol methoxyphenyl triazine",
}
BENEFICIAL_ACTIVES = (
    RETINOID_TERMS
    | BHA_TERMS
    | AHA_TERMS
    | VITAMIN_C_PURE_TERMS
    | VITAMIN_C_GENTLE_TERMS
    | NIACINAMIDE_TERMS
    | {
        "hyaluronic acid",
        "sodium hyaluronate",
        "panthenol",
        "ceramide np",
        "ceramide ap",
        "ceramide eop",
        "ceramides",
        "centella asiatica extract",
        "azelaic acid",
        "alpha arbutin",
        "arbutin",
        "tranexamic acid",
        "squalane",
        "allantoin",
        "zinc pca",
        "glycerin",
    }
)


def _extract_product_classes(product):
    """Identify active ingredient families and clean ingredient tokens in a product."""
    raw_ings = product.get("ingredients") or []
    classes = set()
    matched_actives = []

    for raw in raw_ings:
        norm = _normalize_ing_name(raw)
        if not norm:
            continue
        if norm in RETINOID_TERMS or any(t in norm for t in ("retinol", "retinaldehyde", "adapalene", "tretinoin")):
            classes.add("retinoid")
            matched_actives.append(raw)
        elif norm in BHA_TERMS or "salicylic acid" in norm:
            classes.add("bha")
            matched_actives.append(raw)
        elif norm in AHA_TERMS or any(t in norm for t in ("glycolic acid", "lactic acid", "mandelic acid")):
            classes.add("aha")
            matched_actives.append(raw)
        elif norm in BENZOYL_PEROXIDE_TERMS or "benzoyl peroxide" in norm:
            classes.add("benzoyl_peroxide")
            matched_actives.append(raw)
        elif norm in VITAMIN_C_PURE_TERMS or "ascorbic acid" in norm:
            classes.add("vitamin_c_pure")
            matched_actives.append(raw)
        elif norm in VITAMIN_C_GENTLE_TERMS:
            classes.add("vitamin_c_gentle")
            matched_actives.append(raw)
        elif norm in NIACINAMIDE_TERMS:
            classes.add("niacinamide")
            matched_actives.append(raw)
        elif norm in COPPER_PEPTIDE_TERMS or "copper tripeptide" in norm:
            classes.add("copper_peptide")
            matched_actives.append(raw)
        elif norm in UV_FILTER_TERMS:
            classes.add("sunscreen_uv")

        if norm in BENEFICIAL_ACTIVES and raw not in matched_actives:
            matched_actives.append(raw)

    cat_l = str(product.get("category") or product.get("normalized_category") or "").strip().lower()
    if "sunscreen" in cat_l or "spf" in str(product.get("product_name") or product.get("name") or "").lower():
        classes.add("sunscreen_uv")

    return classes, matched_actives


def _check_shelf(slot_name, products, skin_profile):
    """Evaluate layering conflicts and profile safety for one shelf (AM or PM)."""
    items = list(products or [])
    slot_conflicts = []
    slot_tips = []
    product_summaries = []

    class_to_products = {}
    all_classes = set()

    for idx, prod in enumerate(items):
        prod_name = str(prod.get("product_name") or prod.get("name") or f"Product {idx + 1}").strip()
        classes, actives = _extract_product_classes(prod)
        all_classes.update(classes)
        for cls in classes:
            class_to_products.setdefault(cls, []).append(prod_name)

        allergy_hits = []
        avoid_hits = []
        harmful_hits = []
        for raw in prod.get("ingredients") or []:
            mock_ing = {"name": str(raw), "aliases": [], "functions": [], "avoid_tags": []}
            c_res = check_conflicts(mock_ing, skin_profile or {})
            h_res = detect_harmful_substances(mock_ing)
            if c_res["allergy_conflict"]:
                allergy_hits.extend(c_res["allergy_matches"] or [str(raw)])
            if c_res["avoid_list_conflict"]:
                avoid_hits.extend(c_res["avoid_list_matches"] or [str(raw)])
            if h_res["is_harmful"]:
                harmful_hits.extend(h_res["categories"] or [str(raw)])

        product_summaries.append({
            "product_id": prod.get("product_id") or prod.get("id") or f"{slot_name}-{idx}",
            "product_name": prod_name,
            "brand": prod.get("brand"),
            "category": prod.get("category") or prod.get("normalized_category") or "Skincare",
            "active_families": sorted(classes),
            "key_actives": actives[:5],
            "allergy_hits": sorted(set(allergy_hits)),
            "avoid_hits": sorted(set(avoid_hits)),
            "harmful_hits": sorted(set(harmful_hits)),
        })

        if allergy_hits or avoid_hits or harmful_hits:
            issues = []
            if allergy_hits:
                issues.append(f"allergen match ({', '.join(sorted(set(allergy_hits))[:2])})")
            if avoid_hits:
                issues.append(f"avoid-list item ({', '.join(sorted(set(avoid_hits))[:2])})")
            if harmful_hits:
                issues.append(f"harmful substance flag ({', '.join(sorted(set(harmful_hits))[:2])})")
            slot_conflicts.append({
                "severity": "high",
                "title": f"Profile flag in {prod_name}",
                "products": [prod_name],
                "detail": f"Contains {'; '.join(issues)} based on your skin profile.",
                "suggestion": "Swap this item out for a gentler alternative matched to your profile.",
            })

    def _pair_names(cls_a, cls_b):
        names_a = class_to_products.get(cls_a, [])
        names_b = class_to_products.get(cls_b, [])
        combined = []
        for n in names_a + names_b:
            if n not in combined:
                combined.append(n)
        return combined

    has_acid = bool(all_classes & {"aha", "bha"})
    has_retinoid = "retinoid" in all_classes
    has_bp = "benzoyl_peroxide" in all_classes
    has_vitc_pure = "vitamin_c_pure" in all_classes
    has_copper = "copper_peptide" in all_classes

    if has_retinoid and has_acid:
        acid_names = class_to_products.get("bha", []) + class_to_products.get("aha", [])
        products_involved = list(dict.fromkeys(class_to_products.get("retinoid", []) + acid_names))
        slot_conflicts.append({
            "severity": "high",
            "title": "Retinoid + Exfoliating Acid (AHA/BHA) in the same routine",
            "products": products_involved,
            "detail": "Layering retinoids with salicylic, glycolic, or lactic acid in the same session increases dryness, peeling, and barrier irritation.",
            "suggestion": "Use AHA/BHA in the Morning or on alternate evenings away from your Retinoid.",
        })

    if has_retinoid and has_bp:
        slot_conflicts.append({
            "severity": "high",
            "title": "Retinoid + Benzoyl Peroxide layered together",
            "products": _pair_names("retinoid", "benzoyl_peroxide"),
            "detail": "Benzoyl peroxide can oxidize traditional retinol and sharply raise the chance of redness and peeling.",
            "suggestion": "Keep Benzoyl Peroxide in your Morning (AM) shelf and Retinoid in your Evening (PM) shelf.",
        })

    if has_bp and has_vitc_pure:
        slot_conflicts.append({
            "severity": "high",
            "title": "Benzoyl Peroxide + Vitamin C (Ascorbic Acid)",
            "products": _pair_names("benzoyl_peroxide", "vitamin_c_pure"),
            "detail": "Benzoyl peroxide can oxidize pure Vitamin C on the skin, reducing antioxidant benefits.",
            "suggestion": "Apply Vitamin C in the Morning and Benzoyl Peroxide in the Evening (or on alternate days).",
        })

    if has_retinoid and has_vitc_pure:
        slot_conflicts.append({
            "severity": "medium",
            "title": "Retinoid + Pure Vitamin C in the same session",
            "products": _pair_names("retinoid", "vitamin_c_pure"),
            "detail": "Low-pH ascorbic acid paired immediately with retinoids can overwhelm sensitive or dry skin barriers.",
            "suggestion": "Split them: use Vitamin C in the Morning (AM) and Retinoid at Night (PM).",
        })

    if has_vitc_pure and has_acid:
        acid_names = class_to_products.get("bha", []) + class_to_products.get("aha", [])
        products_involved = list(dict.fromkeys(class_to_products.get("vitamin_c_pure", []) + acid_names))
        slot_conflicts.append({
            "severity": "medium",
            "title": "Pure Vitamin C + Exfoliating Acid (AHA/BHA)",
            "products": products_involved,
            "detail": "Combining strong acidic Vitamin C with AHA/BHA exfoliants in one step can cause stinging and irritation.",
            "suggestion": "Wait 15-20 minutes between layers or move your exfoliant to the Evening routine.",
        })

    if has_copper and (has_acid or has_vitc_pure or has_retinoid):
        other_names = (
            class_to_products.get("bha", [])
            + class_to_products.get("aha", [])
            + class_to_products.get("vitamin_c_pure", [])
            + class_to_products.get("retinoid", [])
        )
        products_involved = list(dict.fromkeys(class_to_products.get("copper_peptide", []) + other_names))
        slot_conflicts.append({
            "severity": "medium",
            "title": "Copper Peptides + Low-pH Acids / Strong Actives",
            "products": products_involved,
            "detail": "Direct acids and low-pH Vitamin C can reduce copper peptide stability when layered together.",
            "suggestion": "Use Copper Peptides on hydrating/recovery mornings or nights separate from exfoliating acids.",
        })

    acid_products = list(dict.fromkeys(class_to_products.get("bha", []) + class_to_products.get("aha", [])))
    if len(acid_products) >= 2:
        slot_conflicts.append({
            "severity": "medium",
            "title": "Multiple exfoliating acid products stacked",
            "products": acid_products,
            "detail": "Using more than one AHA/BHA product in the same shelf risks over-exfoliating the skin barrier.",
            "suggestion": "Pick just one exfoliant per session or alternate days.",
        })

    retinoid_products = list(dict.fromkeys(class_to_products.get("retinoid", [])))
    if len(retinoid_products) >= 2:
        slot_conflicts.append({
            "severity": "high",
            "title": "Duplicate retinoid products in the same shelf",
            "products": retinoid_products,
            "detail": "Layering two retinoid formulas doubles irritation without adding benefit.",
            "suggestion": "Choose one retinoid step for your Evening routine.",
        })

    if slot_name == "AM":
        if has_retinoid:
            slot_conflicts.append({
                "severity": "medium",
                "title": "Retinoid placed in Morning (AM) shelf",
                "products": retinoid_products,
                "detail": "Retinoids degrade in daylight and increase sun sensitivity.",
                "suggestion": "Move retinoid products to your Evening (PM) shelf and wear SPF in the Morning.",
            })
        if items and "sunscreen_uv" not in all_classes:
            slot_tips.append("Add a broad-spectrum sunscreen as your final Morning (AM) step, especially if using actives.")
    elif slot_name == "PM":
        if "sunscreen_uv" in all_classes:
            slot_tips.append("Sunscreen is on your Evening shelf — it is only needed during your Morning (AM) routine.")

    return {
        "slot": slot_name,
        "product_count": len(items),
        "conflicts": slot_conflicts,
        "tips": slot_tips,
        "products": product_summaries,
        "is_compatible": len(slot_conflicts) == 0,
    }


def check_routine_conflicts(am_products, pm_products, skin_profile=None):
    """Analyze AM and PM routine shelves for active layering conflicts and profile flags."""
    profile = _normalize_profile_dict(skin_profile)
    am_report = _check_shelf("AM", am_products, profile)
    pm_report = _check_shelf("PM", pm_products, profile)

    total_conflicts = len(am_report["conflicts"]) + len(pm_report["conflicts"])
    return {
        "am": am_report,
        "pm": pm_report,
        "total_conflicts": total_conflicts,
        "overall_status": "Compatible" if total_conflicts == 0 else "Conflicts detected",
    }


def compare_two_products(products, skin_profile, ingredient_database, ingredient_index=None):
    """Evaluate two products side by side against the user's skin profile."""
    if not products or len(products) < 2:
        raise ValueError("Provide two products to compare.")

    profile = _normalize_profile_dict(skin_profile)
    evaluated = []
    ingredient_sets = []

    for idx, prod in enumerate(products[:2]):
        ing_list = [str(x).strip() for x in (prod.get("ingredients") or []) if str(x).strip()]
        analysis = analyze_ingredients(
            ing_list,
            ingredient_database,
            profile,
            ingredient_index=ingredient_index,
        )
        fn_summary = summarize_product_functions(analysis)

        allergy_conflicts = []
        avoid_conflicts = []
        harmful_flags = []
        suitable_hits = []
        caution_hits = []
        matched_names = []

        for item in analysis:
            label = item.get("matched_name") or item.get("input")
            if item.get("matched_name"):
                matched_names.append(item["matched_name"])
            if item.get("allergy_conflict"):
                allergy_conflicts.extend(item.get("allergy_matches") or [label])
            if item.get("avoid_list_conflict"):
                avoid_conflicts.extend(item.get("avoid_list_matches") or [label])
            if item.get("harmful_substance"):
                harmful_flags.extend(item.get("harmful_categories") or [label])
            comp = str(item.get("compatibility") or "")
            if "Recommended" in comp or "Generally compatible" in comp:
                suitable_hits.append(label)
            elif "Caution" in comp or "Avoid" in comp:
                caution_hits.append(label)

        classes, actives = _extract_product_classes(prod)

        # Compute transparent 0-100 profile safety score
        score = 82
        score -= 28 * len(set(allergy_conflicts))
        score -= 22 * len(set(avoid_conflicts))
        score -= 20 * len(set(harmful_flags))
        score -= 5 * len(set(caution_hits) - set(allergy_conflicts) - set(avoid_conflicts))
        score += min(15, 3 * len(set(actives)))
        score = max(0, min(100, score))

        has_serious_flag = bool(allergy_conflicts or avoid_conflicts or harmful_flags)
        verdict = (
            "Avoid for your profile"
            if (allergy_conflicts or avoid_conflicts)
            else "Use with caution"
            if harmful_flags
            else "Safe profile fit"
        )

        norm_set = {_normalize_ing_name(x) for x in ing_list if _normalize_ing_name(x)}
        ingredient_sets.append(norm_set)

        evaluated.append({
            "product_id": prod.get("product_id") or prod.get("id") or f"compare-{idx}",
            "product_name": prod.get("product_name") or prod.get("name") or f"Product {idx + 1}",
            "brand": prod.get("brand"),
            "category": prod.get("category") or prod.get("normalized_category") or "Skincare",
            "price": prod.get("price"),
            "price_usd": prod.get("price_usd"),
            "rating": prod.get("rating"),
            "image_url": prod.get("image_url") or prod.get("imageUrl"),
            "product_url": prod.get("product_url") or prod.get("url"),
            "ingredients": ing_list,
            "ingredient_count": len(ing_list),
            "safety_score": score,
            "verdict": verdict,
            "has_serious_flag": has_serious_flag,
            "primary_function": fn_summary.get("primary_function"),
            "key_actives": list(dict.fromkeys(actives))[:6],
            "active_families": sorted(classes),
            "allergy_conflicts": sorted(set(allergy_conflicts)),
            "avoid_conflicts": sorted(set(avoid_conflicts)),
            "harmful_flags": sorted(set(harmful_flags)),
            "caution_count": len(set(caution_hits)),
            "suitable_count": len(set(suitable_hits)),
        })

    shared_norm = ingredient_sets[0] & ingredient_sets[1]
    shared_ingredients = sorted(ing for ing in shared_norm if ing not in {"aqua", "water"})[:10]

    first, second = evaluated[0], evaluated[1]
    first_rank = (not first["has_serious_flag"], first["safety_score"], len(first["key_actives"]))
    second_rank = (not second["has_serious_flag"], second["safety_score"], len(second["key_actives"]))

    if first_rank > second_rank and (first["safety_score"] - second["safety_score"] >= 3 or second["has_serious_flag"]):
        winner_id = first["product_id"]
        winner_name = first["product_name"]
        reason = (
            f"{first['product_name']} scores higher ({first['safety_score']} vs {second['safety_score']})"
            + (" with no allergy or harmful flags" if not first["has_serious_flag"] and second["has_serious_flag"] else " for your skin profile.")
        )
    elif second_rank > first_rank and (second["safety_score"] - first["safety_score"] >= 3 or first["has_serious_flag"]):
        winner_id = second["product_id"]
        winner_name = second["product_name"]
        reason = (
            f"{second['product_name']} scores higher ({second['safety_score']} vs {first['safety_score']})"
            + (" with no allergy or harmful flags" if not second["has_serious_flag"] and first["has_serious_flag"] else " for your skin profile.")
        )
    else:
        winner_id = None
        winner_name = "Tie"
        reason = "Both products have very similar safety profiles for your preferences — choose based on category fit or budget."

    return {
        "products": evaluated,
        "shared_ingredients": shared_ingredients,
        "winner_product_id": winner_id,
        "winner_name": winner_name,
        "comparison_summary": reason,
    }
