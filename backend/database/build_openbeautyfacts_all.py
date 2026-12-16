"""Download and export all cosmetic products from the Open Beauty Facts bulk dump."""

import argparse
import csv
import gzip
import json
import re
import sys
import urllib.request
from collections import Counter
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]
ROOT_DIR = BACKEND_DIR.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from database.enrich_products import (  # noqa: E402
    FACIAL_SKINCARE_CATEGORIES,
    classify_product,
    derive_product_concerns,
)
from services.openbeautyfacts_products import (  # noqa: E402
    INGREDIENT_SECTION_LABEL,
    _normalized_key,
)

OBF_DUMP_URL = "https://static.openbeautyfacts.org/data/openbeautyfacts-products.jsonl.gz"
RAW_DUMP_PATH = ROOT_DIR / "dataset" / "raw" / "products" / "openbeautyfacts-products.jsonl.gz"
EXPORT_CSV_PATH = ROOT_DIR / "dataset" / "final" / "openbeautyfacts_all_products.csv"

EXCLUDED_HOUSEHOLD_TAGS = {
    "en:cleaning-products",
    "en:detergents",
    "en:laundry-detergents",
    "en:dishwashing",
    "en:household-cleaners",
    "en:surface-cleaners",
    "en:air-fresheners",
    "en:fabric-softeners",
}

NON_FACIAL_PRIORITY_TAGS = (
    ("Hair Care", ("en:shampoos", "en:hair-conditioners", "en:hair-care", "en:hair", "en:2-in-1-shampoos", "en:anti-dandruff-shampoos", "en:hair-masks", "en:hair-oils", "en:hair-styling")),
    ("Deodorant", ("en:deodorants", "en:roll-on-deodorants", "en:anti-perspirants", "en:antiperspirants")),
    ("Oral Care", ("en:toothpastes", "en:toothpaste", "en:mouthwash", "en:oral-hygiene")),
    ("Nail Care", ("en:nail-makeup", "en:nail-polishes", "en:nail-products", "en:nail-care")),
    ("Fragrance", ("en:perfumes", "en:eaux-de-parfum", "en:eaux-de-toilette", "en:fragrances")),
    ("Shaving", ("en:shaving", "en:after-shaves", "en:shaving-foams", "en:beard-care")),
    ("Baby Care", ("en:baby-wipes", "en:baby-care", "en:moist-wipes")),
    ("Bath & Shower", ("en:showers-and-baths", "en:shower-gels", "en:liquid-soaps", "en:bath-salts", "en:bubble-baths")),
)

NON_FACIAL_PRIORITY_KEYWORDS = (
    ("Hair Care", ("shampoo", "shampooing", "shampoing", "conditioner", "après-shampooing", "apres-shampooing", "hair mask", "masque cheveux", "hair oil", "huile cheveux", "haarspülung", "haarshampoo", "haarkur", "hair spray", "hairspray", "champu", "champú", "acondicionador")),
    ("Deodorant", ("deodorant", "déodorant", "antiperspirant", "anti-perspirant", "anti-transpirant", "deo roll")),
    ("Oral Care", ("toothpaste", "dentifrice", "zahnpasta", "zahncreme", "mouthwash", "bain de bouche", "mundspülung", "pasta de dientes")),
    ("Nail Care", ("nail polish", "nail varnish", "vernis à ongles", "vernis a ongles", "nagellack", "esmalte de uñas")),
    ("Fragrance", ("eau de parfum", "eau de toilette", "eau de cologne", "fragrance mist", "body mist")),
    ("Shaving", ("shaving foam", "shaving gel", "shaving cream", "aftershave", "after-shave", "mousse à raser", "gel à raser")),
    ("Bath & Shower", ("shower gel", "gel douche", "duschgel", "duschbad", "body wash", "bath bomb", "bain moussant")),
)

TAG_CATEGORY_RULES = (
    ("Sunscreen", ("en:sunscreen", "en:suncare", "en:in-sun-protections", "en:sun-protections", "en:after-sun")),
    ("Eye Cream", ("en:eye-creams", "en:eye-care", "en:eye-contour")),
    ("Face Mask", ("en:face-masks", "en:facial-masks", "en:sheet-masks")),
    ("Exfoliator", ("en:exfoliators", "en:face-scrubs", "en:scrubs", "en:peeling")),
    ("Toner", ("en:toners", "en:facial-toners", "en:micellar-waters")),
    ("Serum", ("en:face-serums", "en:serums")),
    ("Cleanser", ("en:cleansers", "en:face-cleansers", "en:facial-cleansers", "en:makeup-removers")),
    ("Moisturizer", ("en:facial-creams", "en:face-creams", "en:moisturizers", "en:day-creams", "en:night-creams", "en:face-care")),
    ("Lip Care", ("en:lip-balms", "en:lip-makeup", "en:lipsticks", "en:lip-care")),
    ("Hand & Foot Care", ("en:hand-creams", "en:foot-creams", "en:hand-care", "en:foot-care")),
    ("Makeup", ("en:makeup", "en:face-makeup", "en:eyes-makeup", "en:mascaras", "en:foundations", "en:eyeliners")),
    ("Bath & Shower", ("en:soaps",)),
    ("Body Care", ("en:body-creams", "en:body-milks", "en:body-lotions", "en:body", "en:body-care")),
)

TEXT_CATEGORY_RULES = (
    ("Sunscreen", ("sunscreen", "sunblock", "sun protection", "spf", "crème solaire", "creme solaire", "lait solaire", "sonnencreme", "sonnenschutz", "protettore solare", "protector solar")),
    ("Eye Cream", ("eye cream", "eye gel", "eye serum", "contour des yeux", "crème yeux", "augencreme")),
    ("Face Mask", ("face mask", "facial mask", "sheet mask", "clay mask", "masque visage", "gesichtsmaske", "mascarilla facial")),
    ("Exfoliator", ("exfoliator", "exfoliating", "gommage", "peeling", "facial scrub", "face scrub")),
    ("Toner", ("toner", "lotion tonique", "tonique visage", "gesichtswasser", "agua micelar", "eau micellaire")),
    ("Serum", ("serum", "sérum", "ampoule")),
    ("Cleanser", ("cleanser", "face wash", "facial wash", "cleansing gel", "cleansing foam", "nettoyant visage", "gel nettoyant", "mousse nettoyante", "waschgel", "reinigungsgel", "démaquillant", "demaquillant")),
    ("Moisturizer", ("moisturizer", "moisturiser", "face cream", "facial cream", "day cream", "night cream", "crème visage", "creme visage", "crème hydratante", "soin hydratant", "gesichtscreme", "tagescreme", "nachtcreme", "crema facial")),
    ("Hair Care", ("shampoo", "shampooing", "shampoing", "conditioner", "après-shampooing", "apres-shampooing", "hair mask", "masque cheveux", "hair oil", "huile cheveux", "haarspülung", "haarshampoo", "haarkur", "hair spray", "hairspray", "laque", "champu", "champú", "acondicionador")),
    ("Deodorant", ("deodorant", "déodorant", "antiperspirant", "anti-perspirant", "anti-transpirant", "deo roll")),
    ("Oral Care", ("toothpaste", "dentifrice", "zahnpasta", "zahncreme", "mouthwash", "bain de bouche", "mundspülung", "pasta de dientes")),
    ("Nail Care", ("nail polish", "nail varnish", "vernis à ongles", "vernis a ongles", "nagellack", "esmalte de uñas", "cuticle")),
    ("Lip Care", ("lip balm", "lip gloss", "lipstick", "baume à lèvres", "baume levres", "rouge à lèvres", "lippenpflege", "labello")),
    ("Hand & Foot Care", ("hand cream", "crème mains", "creme mains", "handcreme", "crema de manos", "foot cream", "crème pieds", "fusscreme")),
    ("Makeup", ("foundation", "concealer", "mascara", "eyeliner", "eyeshadow", "blush", "bronzer", "highlighter", "fond de teint", "anticernes", "bb cream", "cc cream", "powder", "poudre")),
    ("Fragrance", ("eau de parfum", "eau de toilette", "eau de cologne", "perfume", "parfum", "fragrance mist", "body mist")),
    ("Shaving", ("shaving", "aftershave", "after-shave", "mousse à raser", "gel à raser", "rasier", "barbe", "beard")),
    ("Bath & Shower", ("shower gel", "gel douche", "duschgel", "duschbad", "body wash", "bath bomb", "bain moussant", "savon", "seife", "jabon", "jabón", "soap")),
    ("Body Care", ("body lotion", "body cream", "body milk", "body butter", "lait corps", "lait corporel", "crème corps", "körperlotion", "body oil", "huile corps")),
    ("Baby Care", ("baby wipe", "lingettes bébé", "feuchttücher", "baby lotion", "baby wash")),
)

NON_INGREDIENT_PHRASES = (
    "directions:",
    "warnings:",
    "mode d'emploi",
    "for external use",
    "keep out of reach",
    "avoid contact with eyes",
    "do not apply",
    "made in ",
    "distributed by",
)

MULTI_SEP_RE = re.compile(r"[,;\n•·|]+|\s*\(and\)\s*|\s+\band\b\s+", re.I)


def download_dump(url=OBF_DUMP_URL, destination=RAW_DUMP_PATH):
    """Download the Open Beauty Facts JSONL.gz bulk dump if needed."""
    destination.parent.mkdir(parents=True, exist_ok=True)
    print(f"Downloading {url} -> {destination}")
    urllib.request.urlretrieve(url, destination)
    print(f"Downloaded {destination.stat().st_size:,} bytes")
    return destination


def extract_clean_ingredients(ingredients_text):
    """Parse raw INCI / ingredient strings into clean individual tokens."""
    cleaned = INGREDIENT_SECTION_LABEL.sub("", str(ingredients_text or ""))
    if not cleaned.strip():
        return []

    if "," not in cleaned and ";" not in cleaned and "•" not in cleaned and "·" not in cleaned:
        parts = re.split(r"\.\s+", cleaned)
    else:
        parts = MULTI_SEP_RE.split(cleaned)

    tokens = []
    for raw_token in parts:
        token = re.sub(r"\s+\d+(?:\.\d+)?\s*%", "", raw_token)
        token = " ".join(token.strip(" .:-*•·/").split())
        if not token or token.lower() in {"and", "or", "et", "und", "y"}:
            continue
        if len(token) > 100 or len(token) < 2:
            continue
        lower = token.lower()
        if any(phrase in lower for phrase in NON_INGREDIENT_PHRASES):
            continue
        if re.search(r"https?://|www\.", lower):
            continue
        tokens.append(token)

    return tokens


def classify_cosmetic_product(name, raw_category="", categories_tags=None):
    """Classify any Open Beauty Facts cosmetic product into a clean category."""
    tags = {str(t).strip().lower() for t in (categories_tags or []) if t}
    if tags & EXCLUDED_HOUSEHOLD_TAGS:
        return "Excluded"

    name_l = f" {str(name or '').lower()} "
    cat_text = str(raw_category or "").replace("-", " ")
    combined = f"{name_l}{cat_text.lower()} "

    for category, kw_list in NON_FACIAL_PRIORITY_KEYWORDS:
        if any(kw in name_l for kw in kw_list):
            return category

    for category, tag_set in NON_FACIAL_PRIORITY_TAGS:
        if any(tag in tags for tag in tag_set):
            return category

    existing_cat = classify_product(name=name, raw_category=cat_text)
    if existing_cat == "Supplement":
        return "Excluded"
    if existing_cat != "Other":
        return existing_cat

    for category, tag_set in TAG_CATEGORY_RULES:
        if any(tag in tags for tag in tag_set):
            return category

    for category, keywords in TEXT_CATEGORY_RULES:
        if any(kw in combined for kw in keywords):
            return category

    return "Other"


def _format_obf_image_path(code):
    digits = "".join(ch for ch in str(code or "") if ch.isdigit())
    if not digits:
        return ""
    if len(digits) < 13:
        digits = digits.zfill(13)
    return f"{digits[:3]}/{digits[3:6]}/{digits[6:9]}/{digits[9:]}"


def _pick_image_url(record):
    for key in ("image_front_url", "image_url", "image_small_url", "image_front_small_url"):
        val = str(record.get(key) or "").strip()
        if val:
            return val

    images = record.get("images")
    if not isinstance(images, dict) or not images:
        return ""

    code_path = _format_obf_image_path(record.get("code"))
    if not code_path:
        return ""

    lang = str(record.get("lang") or "").strip().lower()
    preferred_keys = ["front_en"]
    if lang and lang != "en":
        preferred_keys.append(f"front_{lang}")
    preferred_keys.extend(
        sorted(k for k in images if isinstance(k, str) and k.startswith("front_") and k not in preferred_keys)
    )
    if "front" in images:
        preferred_keys.append("front")

    for front_key in preferred_keys:
        meta = images.get(front_key)
        if not isinstance(meta, dict):
            continue
        rev = meta.get("rev")
        if not rev:
            continue
        sizes = meta.get("sizes") if isinstance(meta.get("sizes"), dict) else {}
        size = "400" if "400" in sizes or not sizes else ("200" if "200" in sizes else "full")
        return f"https://images.openbeautyfacts.org/images/products/{code_path}/{front_key}.{rev}.{size}.jpg"

    return ""


def build_all_openbeautyfacts_dataset(
    dump_path=RAW_DUMP_PATH,
    export_csv_path=EXPORT_CSV_PATH,
):
    """Extract all valid cosmetic products from the Open Beauty Facts dump into a clean CSV."""
    if not dump_path.exists():
        raise FileNotFoundError(f"Open Beauty Facts dump not found: {dump_path}")

    products = []
    seen_codes = set()
    seen_brand_names = set()
    stats = Counter()

    with gzip.open(dump_path, "rt", encoding="utf-8") as gz_file:
        for line in gz_file:
            stats["total_rows"] += 1
            try:
                record = json.loads(line)
            except json.JSONDecodeError:
                stats["invalid_json"] += 1
                continue

            code = str(record.get("code") or "").strip()
            name = str(
                record.get("product_name_en")
                or record.get("product_name")
                or record.get("generic_name_en")
                or ""
            ).strip()
            brand = str(record.get("brands") or "").strip()
            if brand == "-":
                brand = ""

            if not code or not name:
                stats["missing_code_or_name"] += 1
                continue

            ingredients_text = str(
                record.get("ingredients_text_en")
                or record.get("ingredients_text")
                or ""
            ).strip()
            ingredients = extract_clean_ingredients(ingredients_text)
            if len(ingredients) < 3:
                stats["insufficient_ingredients"] += 1
                continue

            raw_categories = str(record.get("categories") or "").strip()
            categories_tags = record.get("categories_tags") or []
            normalized_cat = classify_cosmetic_product(
                name=name,
                raw_category=raw_categories,
                categories_tags=categories_tags,
            )
            if normalized_cat == "Excluded":
                stats["excluded_non_cosmetic"] += 1
                continue

            brand_name_key = (_normalized_key(brand), _normalized_key(name))
            if code in seen_codes or (brand and brand_name_key in seen_brand_names):
                stats["deduplicated"] += 1
                continue

            seen_codes.add(code)
            if brand:
                seen_brand_names.add(brand_name_key)

            product_dict = {
                "id": code,
                "name": name,
                "brand": brand or "Unknown",
                "category": raw_categories or normalized_cat,
                "normalized_category": normalized_cat,
                "ingredients": ingredients,
                "ingredients_text": ingredients_text,
                "countries": str(record.get("countries") or "").strip(),
                "lang": str(record.get("lang") or "").strip(),
                "image_url": _pick_image_url(record),
                "url": str(record.get("url") or "").strip()
                or f"https://world.openbeautyfacts.org/product/{code}",
                "source": "openbeautyfacts-all",
            }
            concerns = derive_product_concerns(product_dict)
            product_dict["concerns"] = concerns
            products.append(product_dict)
            stats[f"cat::{normalized_cat}"] += 1

    export_csv_path.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = [
        "code",
        "name",
        "brand",
        "category",
        "normalized_category",
        "countries",
        "lang",
        "concerns",
        "ingredients",
        "ingredients_text",
        "image_url",
        "url",
        "source",
    ]
    with open(export_csv_path, "w", encoding="utf-8", newline="") as out_file:
        writer = csv.DictWriter(out_file, fieldnames=fieldnames)
        writer.writeheader()
        for item in products:
            writer.writerow({
                "code": item["id"],
                "name": item["name"],
                "brand": item["brand"],
                "category": item["category"],
                "normalized_category": item["normalized_category"],
                "countries": item["countries"],
                "lang": item["lang"],
                "concerns": "|".join(item["concerns"]),
                "ingredients": " | ".join(item["ingredients"]),
                "ingredients_text": item["ingredients_text"],
                "image_url": item["image_url"],
                "url": item["url"],
                "source": item["source"],
            })

    print(f"Exported {len(products):,} Open Beauty Facts cosmetic products -> {export_csv_path}")
    print(f"Total raw records scanned: {stats['total_rows']:,}")
    print(
        f"Skipped: missing_code_or_name={stats['missing_code_or_name']:,}, "
        f"insufficient_ingredients={stats['insufficient_ingredients']:,}, "
        f"excluded_non_cosmetic={stats['excluded_non_cosmetic']:,}, "
        f"deduplicated={stats['deduplicated']:,}"
    )
    cat_counts = sorted(
        ((k.replace("cat::", ""), v) for k, v in stats.items() if k.startswith("cat::")),
        key=lambda x: x[1],
        reverse=True,
    )
    print("Category distribution:", cat_counts)
    print(
        "Facial skincare subtotal:",
        sum(v for k, v in cat_counts if k in FACIAL_SKINCARE_CATEGORIES),
    )
    return products


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--download",
        action="store_true",
        help="Re-download the latest Open Beauty Facts JSONL.gz dump before building.",
    )
    args = parser.parse_args()
    if args.download or not RAW_DUMP_PATH.exists():
        download_dump()
    build_all_openbeautyfacts_dataset()
