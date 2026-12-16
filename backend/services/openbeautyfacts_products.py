import csv
import re
from pathlib import Path

from database.enrich_products import (
    FACIAL_SKINCARE_CATEGORIES,
    classify_product,
    derive_product_concerns,
)


EXPORT_PATH = (
    Path(__file__).resolve().parents[2]
    / "dataset"
    / "final"
    / "openfoodfacts_export.csv"
)

ALL_EXPORT_PATH = (
    Path(__file__).resolve().parents[2]
    / "dataset"
    / "final"
    / "openbeautyfacts_all_products.csv"
)

NON_FACIAL_NAME = re.compile(
    r"\b(hair|shampoo|conditioner|scalp|curl|styling|keratin|frizz|"
    r"hand|foot|body|lip|deodorant|antiperspirant|toothpaste|"
    r"handwash|bodywash|serum bar|professional serum|"
    r"serum[- ]in[- ]lotion|serum lotion)\b",
    re.I,
)
INGREDIENT_SEPARATOR = re.compile(r",|;|\s*\(and\)\s*|\s+\band\b\s+", re.I)
INGREDIENT_SECTION_LABEL = re.compile(
    r"\b(?:(?:active|inactive)\s+)?ingredients?\s*:\s*",
    re.I,
)


def _ingredient_tokens(ingredients_text):
    cleaned_text = INGREDIENT_SECTION_LABEL.sub("", ingredients_text or "")
    ingredients = []

    for token in INGREDIENT_SEPARATOR.split(cleaned_text):
        token = re.sub(r"\s+\d+(?:\.\d+)?\s*%", "", token)
        token = " ".join(token.strip(" .:-").split())
        if token and token.lower() not in {"and", "or"}:
            ingredients.append(token)

    return ingredients


def _normalized_key(value):
    return " ".join(str(value or "").strip().casefold().split())


def load_india_products(export_path=EXPORT_PATH):
    """Load complete, facial-skincare products from the India Open Beauty Facts export."""
    products = []

    with open(export_path, "r", encoding="utf-8-sig", newline="") as export_file:
        rows = csv.DictReader(export_file, delimiter="\t")
        for row in rows:
            code = str(row.get("code") or "").strip()
            name = str(row.get("product_name_en") or "").strip()
            brand = str(row.get("brands") or "").strip()
            ingredients_text = str(row.get("ingredients_text_en") or "").strip()

            if not code or not name or not brand or brand == "-":
                continue
            if NON_FACIAL_NAME.search(name):
                continue

            category_text = str(row.get("categories") or "").replace("-", " ")
            category = classify_product(name, category_text)
            if category not in FACIAL_SKINCARE_CATEGORIES:
                continue

            ingredients = _ingredient_tokens(ingredients_text)
            if len(ingredients) < 3:
                continue

            product = {
                "id": code,
                "name": name,
                "brand": brand,
                "category": row.get("categories") or category,
                "normalized_category": category,
                "ingredients": ingredients,
                "ingredients_text": ingredients_text,
                "url": str(row.get("link") or "").strip()
                or f"https://world.openbeautyfacts.org/product/{code}",
                "countries": str(row.get("countries") or "").strip() or "India",
                "source": "openbeautyfacts-india",
            }
            product["concerns"] = derive_product_concerns(product)
            products.append(product)

    return products


def _enrich_existing_product(existing, candidate):
    """Copy image_url / url onto an existing product record if missing."""
    if not existing.get("image_url") and candidate.get("image_url"):
        existing["image_url"] = candidate["image_url"]
    if not existing.get("url") and candidate.get("url"):
        existing["url"] = candidate["url"]


def _name_tokens(value):
    return {
        tok for tok in re.findall(r"[a-z0-9]+", str(value or "").casefold())
        if len(tok) >= 2
    }


def _merge_unique_products(existing_products, new_products, label):
    """Append products without duplicating existing IDs or brand/name pairs, enriching missing images."""
    merged = list(existing_products)
    by_id = {}
    by_name_key = {}
    by_brand = {}
    for product in merged:
        pid = str(product.get("id") or "").strip()
        if pid:
            by_id[pid] = product
        if product.get("name"):
            brand_key = _normalized_key(product.get("brand"))
            name_key = _normalized_key(product.get("name"))
            by_name_key[(brand_key, name_key)] = product
            if brand_key and brand_key != "unknown" and not product.get("image_url"):
                by_brand.setdefault(brand_key, []).append((_name_tokens(product.get("name")), product))

    added = 0
    for product in new_products:
        product_id = str(product.get("id") or "").strip()
        brand_key = _normalized_key(product.get("brand"))
        name_key = (brand_key, _normalized_key(product.get("name")))

        existing_match = by_id.get(product_id) or by_name_key.get(name_key)
        if existing_match is not None:
            _enrich_existing_product(existing_match, product)
            if product_id:
                by_id.setdefault(product_id, existing_match)
            by_name_key.setdefault(name_key, existing_match)
            continue

        # Cross-enrich missing images for same-brand products with strong name token overlap
        if product.get("image_url") and brand_key in by_brand:
            cand_tokens = _name_tokens(product.get("name"))
            if cand_tokens:
                for existing_tokens, existing_prod in by_brand[brand_key]:
                    if existing_prod.get("image_url") or not existing_tokens:
                        continue
                    overlap = len(cand_tokens & existing_tokens)
                    union = len(cand_tokens | existing_tokens)
                    smaller = min(len(cand_tokens), len(existing_tokens))
                    if overlap >= 2 and (overlap / smaller) >= 0.70 and (overlap / union) >= 0.55:
                        _enrich_existing_product(existing_prod, product)

        merged.append(product)
        if product_id:
            by_id[product_id] = product
        by_name_key[name_key] = product
        added += 1

    print(f"{label} added: {added}")
    return merged


def merge_india_products(existing_products, export_path=EXPORT_PATH):
    """Append eligible India products without duplicating existing IDs or brand/name pairs."""
    return _merge_unique_products(
        existing_products,
        load_india_products(export_path),
        "Open Beauty Facts India products",
    )


def load_all_openbeautyfacts_products(export_path=ALL_EXPORT_PATH):
    """Load all cleaned Open Beauty Facts cosmetic products from the full CSV export."""
    path = Path(export_path)
    if not path.exists():
        return []

    products = []
    with open(path, "r", encoding="utf-8-sig", newline="") as export_file:
        rows = csv.DictReader(export_file)
        for row in rows:
            code = str(row.get("code") or "").strip()
            name = str(row.get("name") or "").strip()
            brand = str(row.get("brand") or "").strip() or "Unknown"
            ingredients_raw = str(row.get("ingredients") or "").strip()
            ingredients = [
                item.strip()
                for item in ingredients_raw.split(" | ")
                if item.strip()
            ]
            if not code or not name or len(ingredients) < 3:
                continue

            concerns_raw = str(row.get("concerns") or "").strip()
            concerns = [c.strip() for c in concerns_raw.split("|") if c.strip()]
            normalized_cat = str(row.get("normalized_category") or "").strip() or "Other"

            products.append({
                "id": code,
                "name": name,
                "brand": brand,
                "category": str(row.get("category") or "").strip() or normalized_cat,
                "normalized_category": normalized_cat,
                "ingredients": ingredients,
                "ingredients_text": str(row.get("ingredients_text") or "").strip(),
                "concerns": concerns,
                "countries": str(row.get("countries") or "").strip(),
                "lang": str(row.get("lang") or "").strip(),
                "image_url": str(row.get("image_url") or "").strip() or None,
                "url": str(row.get("url") or "").strip()
                or f"https://world.openbeautyfacts.org/product/{code}",
                "source": str(row.get("source") or "").strip() or "openbeautyfacts-all",
            })

    return products


def merge_all_openbeautyfacts_products(existing_products, export_path=ALL_EXPORT_PATH):
    """Append all global Open Beauty Facts cosmetic products without duplicating existing items."""
    return _merge_unique_products(
        existing_products,
        load_all_openbeautyfacts_products(export_path),
        "Open Beauty Facts global cosmetic products",
    )
