
from services.product_loader import load_products


# ==========================================
# SUSPICIOUS TEXT INDICATORS
# ==========================================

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
    "ingredients from organic farming",
    "other information"
]


# ==========================================
# LOAD PRODUCTS
# ==========================================

products = load_products()

suspicious_entries = []


# ==========================================
# AUDIT INGREDIENT ENTRIES
# ==========================================

for product in products:

    for ingredient in product.get("ingredients", []):

        name = str(
            ingredient.get("ingredient_name")
            or ingredient.get("raw_name")
            or ""
        ).strip().lower()

        if not name:
            continue

        reasons = []

        # Long ingredient names
        if len(name) > 120:
            reasons.append("Very long text")

        # Product instructions or packaging text
        for phrase in suspicious_phrases:

            if phrase in name:
                reasons.append(
                    f"Contains instruction text: {phrase}"
                )
                break

        # Many words in one ingredient entry
        if len(name.split()) > 15:
            reasons.append("Too many words in one entry")

        # URL or web address
        if "http://" in name or "https://" in name:
            reasons.append("Contains URL")

        if reasons:

            suspicious_entries.append({
                "product": product.get("name"),
                "ingredient": name,
                "ingredient_id": ingredient.get("ingredient_id"),
                "reasons": reasons
            })


# ==========================================
# DISPLAY RESULTS
# ==========================================

print("\n===== SUSPICIOUS INGREDIENT AUDIT =====")

print("Total products:", len(products))
print("Suspicious entries:", len(suspicious_entries))

for index, item in enumerate(suspicious_entries, start=1):

    print(f"\n{index}. Product: {item['product']}")
    print("Ingredient:", item["ingredient"])
    print("Ingredient ID:", item["ingredient_id"])
    print("Reason:", ", ".join(item["reasons"]))
    print("-" * 60)


print("\nAudit completed. No files were modified.")
