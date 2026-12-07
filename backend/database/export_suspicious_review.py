import csv
from pathlib import Path
from services.product_loader import load_products

suspicious_phrases = [
    "directions",
    "warnings",
    "keep out of reach",
    "external use only",
    "consult a doctor",
    "apply liberally",
    "reapply",
    "sun exposure",
    "poison control",
    "questions or comments",
    "www.",
    "http",
    "other information",
    "ingredients from organic farming",
]

products = load_products()
review_rows = []

for product in products:
    for ingredient in product.get("ingredients", []):
        name = str(
            ingredient.get("ingredient_name")
            or ingredient.get("raw_name")
            or ""
        ).strip()

        lower_name = name.lower()

        if not lower_name:
            continue

        reasons = []

        if len(lower_name) > 120:
            reasons.append("Long entry")

        if len(lower_name.split()) > 15:
            reasons.append("Many words")

        for phrase in suspicious_phrases:
            if phrase in lower_name:
                reasons.append(f"Instruction or packaging text: {phrase}")
                break

        if "http://" in lower_name or "https://" in lower_name:
            reasons.append("URL")

        if reasons:
            review_rows.append({
                "product": product.get("name", ""),
                "ingredient": name,
                "ingredient_id": ingredient.get("ingredient_id"),
                "reasons": "; ".join(reasons),
                "manual_review": "YES"
            })

output_path = Path("data/suspicious_ingredient_review.csv")

with output_path.open("w", newline="", encoding="utf-8-sig") as file:
    writer = csv.DictWriter(
        file,
        fieldnames=[
            "product",
            "ingredient",
            "ingredient_id",
            "reasons",
            "manual_review"
        ]
    )
    writer.writeheader()
    writer.writerows(review_rows)

print("Review report created successfully!")
print("Total suspicious entries:", len(review_rows))
print("Saved to:", output_path)
