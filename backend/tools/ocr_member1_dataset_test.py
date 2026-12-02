import sqlite3
import sys
import tempfile
import textwrap
import time
from pathlib import Path

import cv2
import numpy as np
from rapidfuzz import fuzz

BACKEND = Path(__file__).resolve().parents[1]
REPO_ROOT = BACKEND.parent
DB_PATH = REPO_ROOT / "dataset" / "final" / "skinsafe.db"

sys.path.insert(0, str(BACKEND))
from app.ocr import (  # noqa: E402
    clean_ingredients,
    extract_text,
    get_reader,
    normalize_with_dataset,
    preprocess,
)


def fetch_sample_products(limit=5):
    """Fetch diverse products with ingredient lists from Member 1's skinsafe.db."""
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    try:
        rows = conn.execute(
            """
            SELECT code, product_name, brands, search_term, ingredients_text
            FROM products
            WHERE ingredients_text IS NOT NULL
              AND LENGTH(ingredients_text) BETWEEN 120 AND 450
            GROUP BY search_term
            LIMIT ?
            """,
            (limit,),
        ).fetchall()
        products = []
        for r in rows:
            pi = conn.execute(
                "SELECT ingredient_name FROM product_ingredients WHERE code = ? ORDER BY position",
                (r["code"],),
            ).fetchall()
            products.append({
                "code": r["code"],
                "product_name": r["product_name"],
                "brands": r["brands"],
                "category": r["search_term"],
                "ingredients_text": r["ingredients_text"],
                "truth": [x["ingredient_name"].lower().strip() for x in pi if x["ingredient_name"]],
            })
        return products
    finally:
        conn.close()


def render_label_image(product, out_path, dark_bg=False):
    """Render a realistic product label image from Member 1's dataset text."""
    bg = (35, 35, 35) if dark_bg else (245, 245, 245)
    fg = (240, 240, 240) if dark_bg else (25, 25, 25)
    body = f"DIRECTIONS: Apply daily. INGREDIENTS: {product['ingredients_text']} Made in EU."
    lines = textwrap.wrap(body, width=54)
    height = max(360, 120 + len(lines) * 34)
    img = np.full((height, 1000, 3), bg, dtype=np.uint8)

    y = 55
    cv2.putText(img, (product["brands"] or "SkinSafe")[:30], (40, y), cv2.FONT_HERSHEY_SIMPLEX, 0.85, fg, 2)
    y += 45
    for line in lines:
        cv2.putText(img, line, (40, y), cv2.FONT_HERSHEY_SIMPLEX, 0.62, fg, 1, cv2.LINE_AA)
        y += 32

    cv2.imwrite(str(out_path), img)


def main():
    products = fetch_sample_products(limit=5)
    if not products:
        print("No products found in skinsafe.db")
        return

    get_reader()
    with tempfile.TemporaryDirectory() as tmpdir:
        for idx, prod in enumerate(products):
            img_path = Path(tmpdir) / f"{prod['code']}.png"
            render_label_image(prod, img_path, dark_bg=(idx % 2 == 1))

            t0 = time.time()
            pre = preprocess(img_path, use_threshold=False)
            raw = extract_text(pre)
            secs = round(time.time() - t0, 1)

            cleaned = clean_ingredients(raw)
            normalized = normalize_with_dataset(cleaned)
            pred_names = [item["normalized"] for item in normalized]

            truth = prod["truth"]
            found = sum(1 for t in truth if any(fuzz.WRatio(t, p) >= 85 for p in pred_names))
            recall = round(found / len(truth), 2) if truth else 0.0
            matched_in_db = sum(1 for item in normalized if item["confidence"] >= 88.0)

            print(
                f"[{prod['category']}] {prod['product_name'][:28]:28} | "
                f"{secs:>4}s | extracted={len(cleaned):>2} | db_matched={matched_in_db:>2} | "
                f"truth={len(truth):>2} | recall={recall:.2f}"
            )


if __name__ == "__main__":
    main()
