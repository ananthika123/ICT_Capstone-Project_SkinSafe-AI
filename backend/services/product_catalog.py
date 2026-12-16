import json
import re
from collections import Counter, defaultdict
from difflib import SequenceMatcher
from pathlib import Path

from database.enrich_products import (
    FACIAL_SKINCARE_CATEGORIES,
    derive_product_concerns,
)
from services.recommendation_engine import (
    INGREDIENT_ALIASES,
    get_product_ingredient_list,
    normalize,
)


CURATED_PRODUCTS_PATH = (
    Path(__file__).resolve().parents[2]
    / "dataset"
    / "raw"
    / "products"
    / "curated_skincare_products.json"
)

SEARCH_TOKEN = re.compile(r"[a-z0-9]+", re.I)


def _normalized_key(value):
    return " ".join(str(value or "").strip().casefold().split())


def load_curated_products(products_path=CURATED_PRODUCTS_PATH):
    """Load complete curated skincare records with their supplied ingredient lists."""
    with open(products_path, "r", encoding="utf-8") as products_file:
        rows = json.load(products_file)

    products = []
    for row in rows:
        name = str(row.get("name") or "").strip()
        brand = str(row.get("brand") or "").strip()
        category = str(row.get("normalized_category") or "").strip()
        ingredients_text = str(row.get("ingredients_text") or "").strip()

        if (
            not row.get("id")
            or not name
            or not brand
            or category not in FACIAL_SKINCARE_CATEGORIES
            or not ingredients_text
        ):
            continue

        ingredients = [
            " ".join(item.strip().split())
            for item in re.split(r"[,;\n]+", ingredients_text)
            if item.strip()
        ]
        if len(ingredients) < 3:
            continue

        product = {
            "id": str(row["id"]),
            "name": name,
            "brand": brand,
            "category": category,
            "normalized_category": category,
            "ingredients": ingredients,
            "ingredients_text": ingredients_text,
            "skin_types": row.get("skin_types") or [],
            "source": "curated-skincare",
        }

        price = row.get("price")
        if isinstance(price, (int, float)) and price > 0:
            product["price"] = price
            product["price_source"] = row.get("price_source")

        product["concerns"] = derive_product_concerns(product)
        products.append(product)

    return products


def merge_curated_products(existing_products, products_path=CURATED_PRODUCTS_PATH):
    """Append curated products without duplicate IDs or brand/name pairs."""
    merged = list(existing_products)
    existing_ids = {
        str(product.get("id") or "").strip()
        for product in merged
        if product.get("id")
    }
    existing_names = {
        (_normalized_key(product.get("brand")), _normalized_key(product.get("name")))
        for product in merged
        if product.get("name")
    }
    added = 0

    for product in load_curated_products(products_path):
        product_id = str(product.get("id") or "").strip()
        name_key = (
            _normalized_key(product.get("brand")),
            _normalized_key(product.get("name")),
        )
        if product_id in existing_ids or name_key in existing_names:
            existing_ids.add(product_id)
            existing_names.add(name_key)
            continue

        merged.append(product)
        existing_ids.add(product_id)
        existing_names.add(name_key)
        added += 1

    print(f"Curated skincare products added: {added}")
    return merged


def _get_search_tokens(product):
    cached = product.get("_search_tokens")
    if cached is not None:
        return cached
    tokens = frozenset(
        SEARCH_TOKEN.findall(
            f"{product.get('brand', '')} {product.get('name', '')}".casefold()
        )
    )
    product["_search_tokens"] = tokens
    return tokens


def prepare_search_catalog(products):
    """Precompute search tokens across all catalog products at startup."""
    for product in products or []:
        _get_search_tokens(product)
    return products


def search_catalog_products(products, query, limit=8):
    """Return ingredient-complete catalogue matches across all cosmetic products."""
    query_tokens = list(dict.fromkeys(SEARCH_TOKEN.findall(str(query or "").casefold())))
    if not query_tokens:
        return []

    matches = []
    for product in products:
        ingredients = product.get("ingredients") or []
        if len(ingredients) < 3:
            continue

        product_tokens = _get_search_tokens(product)
        if not product_tokens:
            continue

        scores = []
        exact_matches = 0

        for query_token in query_tokens:
            if query_token in product_tokens:
                scores.append(1.0)
                exact_matches += 1
                continue

            if len(query_token) < 5:
                scores.append(0.0)
                continue

            best_score = max(
                (
                    SequenceMatcher(None, query_token, product_token).ratio()
                    for product_token in product_tokens
                    if len(product_token) >= 5
                    and product_token[0] == query_token[0]
                    and abs(len(product_token) - len(query_token)) <= 3
                ),
                default=0.0,
            )
            scores.append(best_score if best_score >= 0.78 else 0.0)

        score = sum(scores) / len(query_tokens)
        if score < 0.58 or (exact_matches == 0 and score < 0.85):
            continue

        is_facial = 1 if product.get("normalized_category") in FACIAL_SKINCARE_CATEGORIES else 0
        has_price = 1 if isinstance(product.get("price"), (int, float)) else 0
        matches.append((score, exact_matches, is_facial, has_price, product))

    matches.sort(key=lambda match: (match[0], match[1], match[2], match[3]), reverse=True)
    return [
        {
            "id": product.get("id"),
            "name": product.get("name"),
            "brand": product.get("brand"),
            "normalized_category": product.get("normalized_category"),
            "ingredients": product.get("ingredients"),
            "ingredients_text": product.get("ingredients_text"),
            "price": product.get("price"),
            "price_source": product.get("price_source"),
            "image_url": product.get("image_url"),
            "source": product.get("source"),
            "url": product.get("url"),
        }
        for _, _, _, _, product in matches[:limit]
    ]


SIMILARITY_ALIAS_EXTRA = {
    "water": "aqua",
    "eau": "aqua",
    **INGREDIENT_ALIASES,
}


def _normalize_similarity_token(value):
    token = normalize(value)
    if not token:
        return ""
    token = re.sub(r"\s*\([^)]*\)\s*", " ", token)
    token = " ".join(token.split())
    return SIMILARITY_ALIAS_EXTRA.get(token, token)


class IngredientSimilarityIndex:
    """Inverted index over product ingredient sets for fast similarity lookup."""

    def __init__(self, products):
        self.products = list(products or [])
        self.product_sets = []
        self.inverted = defaultdict(list)

        for idx, product in enumerate(self.products):
            tokens = {
                _normalize_similarity_token(tok)
                for tok in get_product_ingredient_list(product)
            }
            tokens.discard("")
            self.product_sets.append(tokens)
            for tok in tokens:
                self.inverted[tok].append(idx)


def find_similar_products_by_ingredients(
    ingredients,
    products=None,
    top_n=5,
    similarity_index=None,
    analyzed_ingredients=None,
):
    """Find the closest matching products in the catalog by ingredient overlap."""
    query_tokens = set()
    for raw in ingredients or []:
        norm = _normalize_similarity_token(raw)
        if norm:
            query_tokens.add(norm)
    for item in analyzed_ingredients or []:
        for key in ("matched_name", "input"):
            norm = _normalize_similarity_token(item.get(key))
            if norm:
                query_tokens.add(norm)

    if not query_tokens:
        return []

    index = similarity_index or IngredientSimilarityIndex(products or [])
    if not index.products:
        return []

    non_water_query = [tok for tok in query_tokens if tok != "aqua"]
    lookup_tokens = non_water_query or list(query_tokens)

    candidate_hits = Counter()
    for tok in lookup_tokens:
        for prod_idx in index.inverted.get(tok, ()):
            candidate_hits[prod_idx] += 1

    min_shared = 2 if len(query_tokens) >= 3 else 1
    scored = []
    for prod_idx, non_water_shared_count in candidate_hits.items():
        if non_water_shared_count < 1:
            continue
        prod_set = index.product_sets[prod_idx]
        if len(prod_set) < 2:
            continue

        shared = query_tokens & prod_set
        if len(shared) < min_shared:
            continue

        union_len = len(query_tokens | prod_set)
        jaccard = len(shared) / union_len if union_len else 0.0
        coverage = len(shared) / len(query_tokens)
        similarity_pct = min(100, max(1, round((0.65 * jaccard + 0.35 * coverage) * 100)))
        if similarity_pct < 15:
            continue

        product = index.products[prod_idx]
        is_obf = 1 if str(product.get("source") or "").startswith("openbeautyfacts") else 0
        ordered_shared = sorted(shared, key=lambda name: (1 if name == "aqua" else 0, name))
        scored.append((
            similarity_pct,
            non_water_shared_count,
            len(shared),
            is_obf,
            product,
            ordered_shared,
        ))

    scored.sort(key=lambda row: (row[0], row[1], row[2], row[3]), reverse=True)
    return [
        {
            "product_id": product.get("id"),
            "product_name": product.get("name"),
            "brand": product.get("brand"),
            "category": product.get("normalized_category") or product.get("category") or "Other",
            "similarity": similarity_pct,
            "shared_ingredients": ordered_shared[:10],
            "shared_count": shared_len,
            "total_ingredients": len(product.get("ingredients") or []),
            "concerns": list(product.get("concerns") or []),
            "image_url": product.get("image_url"),
            "source": product.get("source"),
            "url": product.get("url"),
        }
        for similarity_pct, _, shared_len, _, product, ordered_shared in scored[:top_n]
    ]


def get_top_shop_products(
    products,
    metadata_index=None,
    category=None,
    skin_type="",
    concerns=None,
    allergies=None,
    avoid_ingredients=None,
    max_budget=None,
    query="",
    limit=18,
):
    """Return top recommended cosmetic products for the Shop page."""
    from services.recommendation_engine import recommend_products

    clean_category = str(category or "").strip()
    if clean_category.lower() in {"", "all", "all cosmetics"}:
        effective_category = "All Cosmetics"
    else:
        effective_category = clean_category

    ranked = recommend_products(
        skin_profile={
            "skin_type": skin_type or "",
            "concerns": list(concerns or []),
            "allergies": list(allergies or []),
            "avoid_ingredients": list(avoid_ingredients or []),
            "category": effective_category,
            "max_budget": max_budget,
        },
        analyzed_ingredients=[],
        products=products,
        top_n=max(limit * 4, 80),
        metadata_index=metadata_index,
    )

    product_by_id = {str(p.get("id")): p for p in products if p.get("id") is not None}
    q_tokens = list(dict.fromkeys(SEARCH_TOKEN.findall(str(query or "").casefold())))

    shop_items = []
    for rec in ranked:
        pid = str(rec.get("product_id") or "")
        raw_product = product_by_id.get(pid) or {}
        if q_tokens:
            haystack = _get_search_tokens(raw_product) | {
                normalize(ing) for ing in (rec.get("ingredients") or [])
            }
            if not all(
                tok in haystack or any(tok in word for word in haystack)
                for tok in q_tokens
            ):
                continue

        has_price = 1 if isinstance(rec.get("price"), (int, float)) else 0
        has_image = 1 if rec.get("image_url") else 0
        rating = rec.get("rating") if isinstance(rec.get("rating"), (int, float)) else 0
        shop_items.append((
            has_price,
            has_image,
            rec.get("score", 0) + round(rating * 2),
            {
                **rec,
                "ingredients_text": raw_product.get("ingredients_text") or ", ".join(rec.get("ingredients") or []),
                "concerns": raw_product.get("concerns") or [],
            },
        ))

    shop_items.sort(key=lambda item: (item[0], item[1], item[2]), reverse=True)
    return [item[3] for item in shop_items[:limit]]
