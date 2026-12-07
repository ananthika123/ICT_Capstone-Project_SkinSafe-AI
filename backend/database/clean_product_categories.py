
from collections import Counter
from services.product_loader import load_products


# ==========================================
# CATEGORY DETECTION
# ==========================================

def detect_category(text):

    text = str(text or "").lower()

    # Eye Cream - check before serum and moisturizer
    if any(word in text for word in [
        "eye cream",
        "eye creme",
        "under eye cream",
        "eye contour cream",
        "eye gel",
        "eye treatment"
    ]):
        return "Eye Cream"

    # Sunscreen
    if any(word in text for word in [
        "sunscreen",
        "sun screen",
        "sun protection",
        "sunblock",
        "sun block",
        "sun spray",
        "sun lotion",
        "sun cream",
        "spf"
    ]):
        return "Sunscreen"

    # Cleanser
    if any(word in text for word in [
        "cleanser",
        "cleansing",
        "face wash",
        "facial wash",
        "washing gel",
        "cleansing gel",
        "cleansing foam"
    ]):
        return "Cleanser"

    # Moisturizer
    if any(word in text for word in [
        "moisturizer",
        "moisturiser",
        "hydrating cream",
        "face cream",
        "facial cream",
        "body lotion",
        "body moisturizer",
        "body moisturiser",
        "moisturizing cream",
        "moisturising cream",
        "day cream",
        "night cream"
    ]):
        return "Moisturizer"

    # Serum
    if any(word in text for word in [
        "serum",
        "ampoule"
    ]):
        return "Serum"

    # Toner
    if any(word in text for word in [
        "toner",
        "tonic"
    ]):
        return "Toner"

    # Exfoliator
    if any(word in text for word in [
        "scrub",
        "exfoliator",
        "exfoliating",
        "exfoliation",
        "peeling"
    ]):
        return "Exfoliator"

    # Face Mask
    if any(word in text for word in [
        "face mask",
        "facial mask",
        "sheet mask",
        "clay mask",
        "overnight mask"
    ]):
        return "Face Mask"

    return None


# ==========================================
# NORMALIZE PRODUCT CATEGORY
# ==========================================

def normalize_category(
    category,
    product_name="",
    search_term=""
):

    # Give priority to the actual product name
    detected = detect_category(product_name)

    if detected:
        return detected

    # Check the original product category
    detected = detect_category(category)

    if detected:
        return detected

    # Use search term only as a fallback
    detected = detect_category(search_term)

    if detected:
        return detected

    if not category and not product_name and not search_term:
        return "Unknown"

    return "Other"


# ==========================================
# LOAD PRODUCTS
# ==========================================

products = load_products()


# ==========================================
# CLASSIFY PRODUCTS
# ==========================================

category_counts = Counter()
classified_products = []

for product in products:

    normalized = normalize_category(
        category=product.get("category"),
        product_name=product.get("name"),
        search_term=product.get("search_term")
    )

    category_counts[normalized] += 1

    classified_products.append({
        "name": product.get("name"),
        "original_category": product.get("category"),
        "normalized_category": normalized
    })


# ==========================================
# DISPLAY CATEGORY COUNTS
# ==========================================

print("\n===== UPDATED PRODUCT CATEGORIES =====\n")

for category, count in category_counts.most_common():

    percentage = (count / len(products)) * 100

    print(
        f"{category}: {count} "
        f"({percentage:.2f}%)"
    )

print("\nTotal products:", sum(category_counts.values()))


# ==========================================
# DISPLAY EYE CREAM PRODUCTS
# ==========================================

print("\n===== EYE CREAM PRODUCTS =====\n")

eye_creams = [
    product for product in classified_products
    if product["normalized_category"] == "Eye Cream"
]

for product in eye_creams:

    print("Product:", product["name"])
    print("Original category:", product["original_category"])
    print("-" * 50)

print("Total Eye Cream products:", len(eye_creams))


print("\nCategory inspection completed!")
