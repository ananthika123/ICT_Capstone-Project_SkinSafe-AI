# Final Dataset

Normalized production-ready files for SkinSafe AI:

- `skinsafe.db` — SQLite database containing standardized `ingredients`, `synonyms`, `products`, and `product_ingredients`.
- `ingredients.csv` — Standardized ingredient records (29,409 rows) with identifiers, functions, and safety flags.
- `synonyms.csv` — Synonym-to-ingredient mappings used for OCR normalization and RapidFuzz matching.
- `products.csv` — Cleaned skincare product records (367 skincare products after filtering and barcode deduplication).
- `product_ingredients.csv` — Linked product-ingredient mappings.
- `ingredient_references.csv` — Safety and reference metadata.
