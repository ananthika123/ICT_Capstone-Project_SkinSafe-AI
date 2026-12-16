import csv
import json
import re
import urllib.request
from collections import Counter
from pathlib import Path

from services.product_loader import load_products

BASE_DIR = Path(__file__).resolve().parent.parent
ROOT_DIR = BASE_DIR.parent
SEPHORA_PATH = ROOT_DIR / "dataset" / "raw" / "products" / "sephora_cosmetics.csv"
OUTPUT_PATH = BASE_DIR / "data" / "clean_products.json"

CURRENCY_TO_INR = {
    "INR": 1.0,
    "USD": 85.0,
    "EUR": 92.0,
    "GBP": 108.0,
    "SGD": 63.0,
    "NOK": 7.8,
    "CAD": 61.0,
    "AUD": 55.0,
}

FACIAL_SKINCARE_CATEGORIES = {
    "Moisturizer",
    "Cleanser",
    "Serum",
    "Sunscreen",
    "Toner",
    "Exfoliator",
    "Eye Cream",
    "Face Mask",
}


def _norm_text(value):
    return re.sub(r"\s+", " ", str(value or "").strip().lower())


def classify_product(name, raw_category="", fallback_label=""):
    """Classify a product strictly into facial skincare categories or separated non-facial categories."""
    name_l = _norm_text(name)
    cat_l = _norm_text(raw_category)
    fb_l = _norm_text(fallback_label)
    combined = f"{name_l} {cat_l}".strip()

    # 1. Separate non-facial / supplements / kits / self-tanners / makeup / soap items
    if any(k in name_l for k in ("supplement", "dietary supplement", "gummy", "capsule", "tablet")):
        return "Supplement"
    if any(k in name_l for k in ("starter kit", "renewal kit", "value set", "the littles", "clay trio")) or (
        any(w in f" {name_l} " for w in (" duo ", " kit ", " set ")) and "duo" not in fb_l
    ) or name_l.endswith((" duo", " kit", " set")) or ("collection" in name_l and "rainforest of the sea" not in name_l and "resort collection" not in name_l):
        return "Kit / Set"
    if any(k in name_l for k in ("sunless tan", "self tan", "self-tan")):
        return "Self-Tanner"
    if any(k in name_l for k in ("pore treatment strips", "pore strip", "nose strip")):
        return "Other"
    if any(k in combined for k in ("lip balm", "lip mask", "lip sleeping", "lip cream", "lip shield", "dudak")):
        return "Lip Care"
    if any(k in combined for k in ("hand cream", "hand mask", "feet cream", "foot cream", "hand and body", "el bakım", "el ve vücut")):
        return "Hand & Foot Care"
    if any(k in combined for k in ("foundation", "concealer", "highlighter", "lumi glotion", "face makeup", "cc undereye corrector", "bronzing beauty balm", "sunshine drops")):
        return "Makeup"
    if any(k in name_l for k in ("primer", "priming filter", "primerizer", "d-bronzi")) and "spf" not in name_l and "sunscreen" not in name_l:
        return "Makeup"
    if any(k in combined for k in (
        "body lotion", "body butter", "body moisturizer", "body moisturiser",
        "body milk", "body cream", "vücut losyonu", "body wash", "body mist",
        "body spray", "after-sun", "after sun", "anti-cellulite", "scar cream",
        "petroleum jelly", "vazelin", "body sunscreens",
    )):
        return "Body Care"
    if any(k in combined for k in ("castile soap", "olive oil soap", "bar soap", "detox soap", "sabun", "cream soap")) and "face cleanser" not in name_l:
        return "Body Care"

    # 2. Detect true facial category from product name first (overrides noisy marketplace labels)
    if any(k in name_l for k in (
        "eye cream", "eye creme", "eye gel", "eye concentrate", "eye bomb",
        "eye contour", "under-eye", "under eye", "eye treatment", "eye serum",
        "eye complex", "eyelid", "all about eyes", "eye lift", "eye patches", "undereye patches",
    )) or cat_l == "eye cream":
        return "Eye Cream"
    if any(k in name_l for k in ("toner", "tonic", "tonique")):
        return "Toner"
    if any(k in name_l for k in ("peel", "peeling", "exfoliator", "exfoliating", "scrub", "babyfacial", "enzyme powder", "rice polish", "clearing pads")):
        return "Exfoliator"
    if any(k in name_l for k in ("sunscreen", "sun screen", "sunblock", "sun protection", "uv protector", "sun lotion", "sun cream", "sun spray", "spf")) or cat_l == "sunscreen":
        return "Sunscreen"
    if any(k in name_l for k in ("cleanser", "face wash", "facial wash", "cleansing gel", "cleansing foam", "cleansing balm", "cleansing oil", "cleansing water", "micellar", "makeup remover", "temizleme")):
        return "Cleanser"
    if any(k in name_l for k in (
        "face mask", "facial mask", "sheet mask", "clay mask", "overnight mask",
        "sleeping mask", "treatment mask", "jet lag mask", "honey potion", "masque", " mask",
        "supermud", "gravitymud", "thirstymud", "youthmud", "flashmud", "powermud", "instamud",
    )):
        return "Face Mask"
    if any(k in name_l for k in ("serum in cream", "serum infused moisturizer", "serum moisturizer lotion")):
        return "Moisturizer"
    if any(k in name_l for k in ("moisturizer", "moisturiser", "water cream", "gel cream", "whipped cream", "polypeptide cream", "hydrating cream", "face cream", "facial cream", "day cream", "night cream", "wrinkle cream", "contouring cream", "crema facial", "nemlendirici", "facial oil", "treatment lotion", "clearing lotion")):
        return "Moisturizer"
    if any(k in name_l for k in ("serum", "ampoule", "dark spot solution", "glycolic night", "lactic acid treatment")):
        return "Serum"

    # 3. Fallback to explicit Sephora / OpenBeautyFacts category hints
    label_map = {
        "moisturizer": "Moisturizer",
        "cleanser": "Cleanser",
        "treatment": "Serum",
        "face mask": "Face Mask",
        "eye cream": "Eye Cream",
        "sun protect": "Sunscreen",
    }
    if fb_l in label_map:
        return label_map[fb_l]

    if "sunscreen" in cat_l or "sun protection" in cat_l:
        return "Sunscreen"
    if "eye" in cat_l:
        return "Eye Cream"
    if "toner" in cat_l:
        return "Toner"
    if "exfoliator" in cat_l or "scrub" in cat_l:
        return "Exfoliator"
    if "face mask" in cat_l or "facial mask" in cat_l:
        return "Face Mask"
    if "cleanser" in cat_l or "face wash" in cat_l:
        return "Cleanser"
    if "serum" in cat_l:
        return "Serum"
    if "moisturizer" in cat_l or "moisturiser" in cat_l or "facial cream" in cat_l:
        return "Moisturizer"

    return "Other"


def derive_product_concerns(product):
    """Derive target skin concerns for a product from its active ingredients and product title."""
    from services.recommendation_engine import (
        CONCERN_INGREDIENTS,
        CONCERN_NAME_KEYWORDS,
        get_product_ingredient_list,
    )

    ordered = get_product_ingredient_list(product)
    ing_set = set(ordered)
    top_set = set(ordered[:12])
    name_l = _norm_text(product.get("name"))

    derived = []
    for concern, active_set in CONCERN_INGREDIENTS.items():
        if concern == "sun protection":
            continue
        matched_top = ing_set & active_set & top_set
        matched_any = ing_set & active_set
        name_hit = any(kw in name_l for kw in CONCERN_NAME_KEYWORDS.get(concern, ()))
        if matched_top or len(matched_any) >= 2 or (matched_any and name_hit):
            derived.append(concern)

    if product.get("normalized_category") == "Sunscreen" or "spf" in name_l or "sunscreen" in name_l:
        derived.append("sun protection")

    return sorted(set(derived))


def fetch_open_prices_map(barcodes):
    """Fetch available barcode prices from Open Prices API and normalize to INR."""
    price_map = {}
    codes = [str(code).strip() for code in barcodes if code]
    for i in range(0, len(codes), 50):
        batch = codes[i : i + 50]
        url = (
            "https://prices.openfoodfacts.org/api/v1/prices?product_code__in="
            + ",".join(batch)
            + "&size=100"
        )
        try:
            with urllib.request.urlopen(url, timeout=10) as resp:
                data = json.loads(resp.read().decode("utf-8"))
        except Exception as err:
            print(f"Open Prices batch fetch skipped ({err})")
            continue

        for item in data.get("items", []):
            code = str(item.get("product_code") or "").strip()
            raw_price = item.get("price")
            currency = str(item.get("currency") or "").upper()
            if not code or not isinstance(raw_price, (int, float)) or raw_price <= 0:
                continue
            rate = CURRENCY_TO_INR.get(currency)
            if not rate:
                continue
            inr_price = round(raw_price * rate)
            if code not in price_map:
                price_map[code] = {
                    "price": inr_price,
                    "original_price": raw_price,
                    "original_currency": currency,
                    "price_source": "Open Prices",
                }
    return price_map


def load_sephora_products():
    """Load Sephora skincare dataset with prices, categories, skin types, and ingredient lists."""
    products = []
    if not SEPHORA_PATH.exists():
        print("Sephora CSV not found:", SEPHORA_PATH)
        return products

    with open(SEPHORA_PATH, "r", encoding="utf-8-sig", errors="ignore") as file:
        reader = csv.DictReader(file)
        for idx, row in enumerate(reader, start=1):
            name = str(row.get("Name") or "").strip()
            brand = str(row.get("Brand") or "").strip()
            raw_ingredients = str(row.get("Ingredients") or "").strip()
            if not name or not raw_ingredients:
                continue
            lower_ing = raw_ingredients.lower()
            if (
                lower_ing.startswith("visit ")
                or "no info" in lower_ing
                or len(raw_ingredients.split(",")) < 3
            ):
                continue

            try:
                usd_price = float(row.get("Price") or 0)
            except ValueError:
                usd_price = 0
            if usd_price <= 0:
                continue

            normalized_cat = classify_product(
                name=name,
                raw_category=row.get("Label") or "",
                fallback_label=row.get("Label") or "",
            )
            if normalized_cat not in FACIAL_SKINCARE_CATEGORIES:
                continue

            skin_types = []
            for key, label in (
                ("Combination", "combination"),
                ("Dry", "dry"),
                ("Normal", "normal"),
                ("Oily", "oily"),
                ("Sensitive", "sensitive"),
            ):
                if str(row.get(key) or "").strip() == "1":
                    skin_types.append(label)

            parsed_ingredients = [
                part.strip().rstrip(".")
                for part in raw_ingredients.split(",")
                if part.strip()
            ]
            if len(parsed_ingredients) < 3:
                continue

            products.append({
                "id": f"sephora-{idx}",
                "name": name,
                "brand": brand or None,
                "category": row.get("Label") or normalized_cat,
                "normalized_category": normalized_cat,
                "price": round(usd_price * CURRENCY_TO_INR["USD"]),
                "price_usd": usd_price,
                "price_source": "Sephora dataset",
                "rating": float(row["Rank"]) if row.get("Rank") else None,
                "skin_types": skin_types,
                "ingredients_text": raw_ingredients,
                "ingredients": parsed_ingredients,
                "source": "sephora",
            })
            products[-1]["concerns"] = derive_product_concerns(products[-1])

    return products


def build_enriched_products():
    obf_products = load_products()
    open_prices = fetch_open_prices_map([p.get("id") for p in obf_products])
    print(f"OpenBeautyFacts products: {len(obf_products)} | Open Prices matched: {len(open_prices)}")

    final_products = []
    seen_keys = set()

    for product in obf_products:
        name = str(product.get("name") or "").strip()
        brand = str(product.get("brand") or "").strip()
        normalized_cat = classify_product(
            name=name,
            raw_category=product.get("category") or "",
            fallback_label=product.get("search_term") or "",
        )
        product["normalized_category"] = normalized_cat
        product["source"] = "openbeautyfacts"
        product["concerns"] = derive_product_concerns(product)

        code = str(product.get("id") or "").strip()
        if code in open_prices:
            product.update(open_prices[code])

        seen_keys.add((brand.lower(), name.lower()))
        final_products.append(product)

    sephora_products = load_sephora_products()
    added_sephora = 0
    for item in sephora_products:
        key = (str(item.get("brand") or "").lower(), str(item.get("name") or "").lower())
        if key in seen_keys:
            continue
        seen_keys.add(key)
        final_products.append(item)
        added_sephora += 1

    with open(OUTPUT_PATH, "w", encoding="utf-8") as file:
        json.dump(final_products, file, indent=2, ensure_ascii=False)

    print(f"Added Sephora priced products: {added_sephora}")
    print(f"Total clean products: {len(final_products)}")
    print(f"Total with INR price: {sum(1 for p in final_products if isinstance(p.get('price'), (int, float)))}")
    print("Category distribution:", Counter(p.get("normalized_category") for p in final_products))


if __name__ == "__main__":
    build_enriched_products()
