import math
from collections import Counter, defaultdict

from services.recommendation_engine import (
    is_cleansing_surfactant_ingredient,
    is_uv_filter_ingredient,
    normalize,
)

MODEL_CATEGORIES = {"Sunscreen", "Moisturizer", "Serum", "Cleanser"}


def _extract_product_ingredients(product):
    """Extract normalized ingredient tokens from a product record."""
    tokens = []
    for item in product.get("ingredients", []):
        if isinstance(item, dict):
            name = item.get("ingredient_name") or item.get("raw_name") or ""
        else:
            name = str(item or "")
        normalized = normalize(name)
        if normalized:
            tokens.append(normalized)
    return tokens


def infer_category_from_text(raw_text):
    """Detect explicit product category keywords in OCR label text."""
    text = f" {normalize(raw_text)} "
    if not text.strip():
        return None

    rules = [
        ("Eye Cream", ("eye cream", "eye gel", "eye serum", "under eye", "under-eye", "eye contour")),
        ("Sunscreen", ("sunscreen", "sunblock", "sun protection", " spf ")),
        ("Cleanser", ("cleanser", "face wash", "facial wash", "cleansing gel", "cleansing foam")),
        ("Moisturizer", ("moisturizer", "moisturiser", "moisturizing cream", "day cream", "night cream", "hydrating cream", "face cream", "lotion")),
        ("Serum", ("serum", "ampoule")),
        ("Toner", ("toner", "tonic")),
        ("Exfoliator", ("exfoliator", "exfoliating", "scrub", "peeling")),
        ("Face Mask", ("face mask", "facial mask", "sheet mask", "clay mask")),
    ]
    for category, keywords in rules:
        if any(keyword in text for keyword in keywords):
            return category
    return None


class IngredientCategoryPredictor:
    """Lightweight Multinomial Naive Bayes predictor trained on product ingredient lists."""

    def __init__(self, products, ingredient_database=None):
        self.cat_counts = Counter()
        self.word_counts = defaultdict(Counter)
        self.class_totals = Counter()
        self.vocab = set()
        self.total_docs = 0
        self.ingredient_functions = {}

        for ing in ingredient_database or []:
            fns = [normalize(f) for f in (ing.get("functions") or []) if normalize(f)]
            if not fns:
                continue
            for key in [ing.get("name")] + list(ing.get("aliases") or []):
                norm_key = normalize(key)
                if norm_key and norm_key not in self.ingredient_functions:
                    self.ingredient_functions[norm_key] = fns

        for product in products or []:
            category = product.get("normalized_category")
            if category not in MODEL_CATEGORIES:
                continue
            tokens = set(_extract_product_ingredients(product))
            if len(tokens) < 3:
                continue
            self.cat_counts[category] += 1
            self.total_docs += 1
            for token in tokens:
                self.word_counts[category][token] += 1
                self.class_totals[category] += 1
                self.vocab.add(token)

    def predict(self, ingredients, raw_text=""):
        """Predict product category from label text, CosIng functions, and ingredient history."""
        text_match = infer_category_from_text(raw_text)
        if text_match:
            return {
                "category": text_match,
                "confidence": "high",
                "source": "label_text",
            }

        normalized_inputs = [
            normalize(item)
            for item in (ingredients or [])
            if normalize(item)
        ]
        if not normalized_inputs:
            return {"category": None, "confidence": "low", "source": "none"}

        unique_tokens = set(normalized_inputs)

        has_cleansing_signature = any(
            is_cleansing_surfactant_ingredient([token], self.ingredient_functions.get(token, []))
            for token in unique_tokens
        )
        has_uv_signature = any(
            is_uv_filter_ingredient([token], self.ingredient_functions.get(token, []))
            for token in unique_tokens
        )

        if has_cleansing_signature:
            return {
                "category": "Cleanser",
                "confidence": "high",
                "source": "ingredient_signature",
            }

        if has_uv_signature:
            return {
                "category": "Sunscreen",
                "confidence": "high",
                "source": "ingredient_signature",
            }

        if not self.total_docs or not self.vocab:
            return {"category": None, "confidence": "low", "source": "none"}

        vocab_size = len(self.vocab)
        scores = {}
        for category, doc_count in self.cat_counts.items():
            log_prob = math.log(doc_count / self.total_docs)
            denom = self.class_totals[category] + vocab_size
            counts = self.word_counts[category]
            for token in unique_tokens:
                log_prob += math.log((counts[token] + 1) / denom)
            scores[category] = log_prob

        ranked = sorted(scores.items(), key=lambda pair: pair[1], reverse=True)
        best_category, best_score = ranked[0]
        second_score = ranked[1][1] if len(ranked) > 1 else best_score
        margin = best_score - second_score

        return {
            "category": best_category,
            "confidence": "medium" if margin >= 1.5 else "low",
            "source": "ingredient_model",
        }
