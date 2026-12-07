# Dataset Directory

This directory contains the raw, processed, and final cleaned cosmetic ingredient and product datasets built by Member 1.

- `raw/` — Original source datasets (Open Beauty Facts product exports, BEAUTEE & CureSkin ingredient data, EU CosIng glossary, and safety reference data).
- `processed/` — Intermediate cleaned and review datasets (`products_clean.csv`, `products_excluded_review.csv`, `flag_conflicts.csv`, `unmatched_ingredients.csv`, `cosing_review.csv`).
- `final/` — Final normalized tables and SQLite database (`skinsafe.db`, `ingredients.csv`, `synonyms.csv`, `products.csv`, `product_ingredients.csv`, `ingredient_references.csv`).
