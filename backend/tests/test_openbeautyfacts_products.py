import csv
import sys
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[1]
if str(BACKEND) not in sys.path:
    sys.path.insert(0, str(BACKEND))

from services.openbeautyfacts_products import (
    load_all_openbeautyfacts_products,
    load_india_products,
    merge_all_openbeautyfacts_products,
    merge_india_products,
)
from services.product_catalog import (
    IngredientSimilarityIndex,
    find_similar_products_by_ingredients,
    get_top_shop_products,
    search_catalog_products,
)
from services.product_function_analyzer import (
    derive_dataset_benefits,
    summarize_product_functions,
)
from services.recommendation_engine import recommend_products


def _write_export(path, rows):
    fields = [
        "code",
        "product_name_en",
        "brands",
        "categories",
        "countries",
        "ingredients_text_en",
        "link",
    ]
    with open(path, "w", encoding="utf-8", newline="") as export_file:
        writer = csv.DictWriter(export_file, fieldnames=fields, delimiter="\t")
        writer.writeheader()
        writer.writerows(rows)


def test_loads_complete_facial_products_and_skips_non_facial_or_incomplete_rows(tmp_path):
    export_path = tmp_path / "india.tsv"
    _write_export(
        export_path,
        [
            {
                "code": "1001",
                "product_name_en": "Daily Face Serum",
                "brands": "Example",
                "categories": "face-care",
                "countries": "India",
                "ingredients_text_en": "Ingredients: Aqua, Niacinamide, Glycerin 2%, Phenoxyethanol",
            },
            {
                "code": "1002",
                "product_name_en": "Curl Enhancing Hair Mask",
                "brands": "Example",
                "categories": "hair-care",
                "countries": "India",
                "ingredients_text_en": "Water, Glycerin, Cetearyl Alcohol, Fragrance",
            },
            {
                "code": "1003",
                "product_name_en": "Daily Face Moisturizer",
                "brands": "Example",
                "categories": "face-care",
                "countries": "India",
                "ingredients_text_en": "Aqua, Glycerin",
            },
        ],
    )

    products = load_india_products(export_path)

    assert len(products) == 1
    assert products[0]["id"] == "1001"
    assert products[0]["normalized_category"] == "Serum"
    assert products[0]["ingredients"] == [
        "Aqua",
        "Niacinamide",
        "Glycerin",
        "Phenoxyethanol",
    ]
    assert products[0]["source"] == "openbeautyfacts-india"
    assert products[0]["url"] == "https://world.openbeautyfacts.org/product/1001"


def test_merge_deduplicates_by_barcode_and_brand_name(tmp_path):
    export_path = tmp_path / "india.tsv"
    _write_export(
        export_path,
        [
            {
                "code": "1001",
                "product_name_en": "Daily Face Serum",
                "brands": "Example",
                "categories": "face-care",
                "countries": "India",
                "ingredients_text_en": "Aqua, Niacinamide, Glycerin, Phenoxyethanol",
            },
            {
                "code": "1002",
                "product_name_en": "Daily Face Serum",
                "brands": "Example",
                "categories": "face-care",
                "countries": "India",
                "ingredients_text_en": "Aqua, Niacinamide, Glycerin, Phenoxyethanol",
            },
            {
                "code": "1003",
                "product_name_en": "Hydrating Face Serum",
                "brands": "Second Example",
                "categories": "face-care",
                "countries": "India",
                "ingredients_text_en": "Aqua, Panthenol, Glycerin, Phenoxyethanol",
            },
        ],
    )
    existing = [{"id": "1001", "name": "Daily Face Serum", "brand": "Example"}]

    merged = merge_india_products(existing, export_path)

    assert len(merged) == 2
    assert merged[1]["id"] == "1003"


def test_all_openbeautyfacts_loader_search_and_recommendations(tmp_path):
    all_csv = tmp_path / "openbeautyfacts_all_products.csv"
    fields = [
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
    with open(all_csv, "w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerow({
            "code": "2001",
            "name": "Gentle Repair Shampoo",
            "brand": "Botanica",
            "category": "Shampoos",
            "normalized_category": "Hair Care",
            "countries": "France",
            "lang": "en",
            "concerns": "sensitivity",
            "ingredients": "Aqua | Cocamidopropyl Betaine | Panthenol | Glycerin",
            "ingredients_text": "Aqua, Cocamidopropyl Betaine, Panthenol, Glycerin",
            "image_url": "",
            "url": "https://world.openbeautyfacts.org/product/2001",
            "source": "openbeautyfacts-all",
        })
        writer.writerow({
            "code": "2002",
            "name": "Fragrance Repair Shampoo",
            "brand": "Botanica",
            "category": "Shampoos",
            "normalized_category": "Hair Care",
            "countries": "France",
            "lang": "en",
            "concerns": "",
            "ingredients": "Aqua | Sodium Laureth Sulfate | Parfum | Glycerin",
            "ingredients_text": "Aqua, Sodium Laureth Sulfate, Parfum, Glycerin",
            "image_url": "",
            "url": "https://world.openbeautyfacts.org/product/2002",
            "source": "openbeautyfacts-all",
        })

    loaded = load_all_openbeautyfacts_products(all_csv)
    assert len(loaded) == 2
    assert loaded[0]["normalized_category"] == "Hair Care"

    catalog = merge_all_openbeautyfacts_products([], all_csv)
    search_hits = search_catalog_products(catalog, "Gentle Repair Shampoo")
    assert len(search_hits) >= 1
    assert search_hits[0]["id"] == "2001"
    assert search_hits[0]["normalized_category"] == "Hair Care"

    recs = recommend_products(
        skin_profile={
            "skin_type": "sensitive",
            "concerns": ["sensitivity"],
            "allergies": ["perfume"],
            "category": "Hair Care",
        },
        analyzed_ingredients=[],
        products=catalog,
        top_n=5,
    )
    assert [rec["product_id"] for rec in recs] == ["2001"]

    all_recs = recommend_products(
        skin_profile={
            "skin_type": "sensitive",
            "concerns": ["sensitivity"],
            "allergies": ["perfume"],
            "category": "All Cosmetics",
        },
        analyzed_ingredients=[],
        products=catalog,
        top_n=5,
    )
    assert [rec["product_id"] for rec in all_recs] == ["2001"]
    assert all(
        "Community-contributed product data" not in w
        for rec in all_recs
        for w in rec.get("warnings", [])
    )


def test_ingredient_similarity_and_dataset_benefits_from_openbeautyfacts():
    catalog = [
        {
            "id": "3001",
            "name": "Hydrating Gentle Shampoo",
            "brand": "PureHair",
            "normalized_category": "Hair Care",
            "ingredients": ["Aqua", "Cocamidopropyl Betaine", "Panthenol", "Glycerin", "Sodium Benzoate"],
            "concerns": ["dryness", "sensitivity"],
            "source": "openbeautyfacts-all",
            "url": "https://world.openbeautyfacts.org/product/3001",
        },
        {
            "id": "3002",
            "name": "Daily Sun Fluid SPF 50",
            "brand": "SunShield",
            "normalized_category": "Sunscreen",
            "ingredients": ["Aqua", "Zinc Oxide", "Glycerin", "Niacinamide"],
            "concerns": ["sun protection"],
            "source": "openbeautyfacts-all",
            "url": "https://world.openbeautyfacts.org/product/3002",
        },
    ]
    index = IngredientSimilarityIndex(catalog)
    similar = find_similar_products_by_ingredients(
        ["Water", "Cocamidopropyl Betaine", "Panthenol", "Glycerin"],
        products=catalog,
        top_n=3,
        similarity_index=index,
    )
    assert len(similar) >= 1
    assert similar[0]["product_id"] == "3001"
    assert similar[0]["similarity"] >= 60

    analyzed = [
        {
            "input": "Panthenol",
            "matched_name": "Panthenol",
            "functions": ["Humectant", "Hair conditioning"],
        },
        {
            "input": "Glycerin",
            "matched_name": "Glycerin",
            "functions": ["Humectant"],
        },
    ]
    summary = summarize_product_functions(analyzed)
    benefits = derive_dataset_benefits(
        analyzed,
        similar_products=similar,
        product_function_summary=summary,
    )
    assert any("Hair Care" in b for b in benefits)
    assert any("dryness" in b.lower() or "moisture" in b.lower() for b in benefits)


def test_get_top_shop_products_filters_by_allergies_budget_and_prioritizes_priced_items():
    catalog = [
        {
            "id": "s1",
            "name": "Niacinamide Serum",
            "brand": "CleanBrand",
            "normalized_category": "Serum",
            "ingredients": ["Aqua", "Niacinamide", "Glycerin"],
            "price": 599,
            "rating": 4.8,
            "image_url": "https://example.com/s1.jpg",
            "concerns": ["acne", "oiliness"],
        },
        {
            "id": "s2",
            "name": "Perfumed Serum",
            "brand": "Scented",
            "normalized_category": "Serum",
            "ingredients": ["Aqua", "Niacinamide", "Parfum", "Glycerin"],
            "price": 499,
            "rating": 4.9,
            "image_url": "https://example.com/s2.jpg",
            "concerns": ["acne"],
        },
        {
            "id": "s3",
            "name": "Budget-Over Serum",
            "brand": "Luxury",
            "normalized_category": "Serum",
            "ingredients": ["Aqua", "Niacinamide", "Glycerin"],
            "price": 2500,
            "rating": 5.0,
        },
    ]

    items = get_top_shop_products(
        catalog,
        category="Serum",
        allergies=["perfume"],
        max_budget=1000,
        query="niacinamide",
        limit=10,
    )
    assert [item["product_id"] for item in items] == ["s1"]


def test_merge_enriches_missing_image_url_from_openbeautyfacts():
    from services.openbeautyfacts_products import _merge_unique_products

    existing = [
        {
            "id": "curated-cerave-foaming",
            "name": "Foaming Facial Cleanser",
            "brand": "CeraVe",
            "normalized_category": "Cleanser",
            "ingredients": ["Aqua", "Glycerin", "Niacinamide", "Ceramide NP"],
            "price": 1299,
        }
    ]
    obf_items = [
        {
            "id": "3337875597357",
            "name": "Foaming Facial Cleanser",
            "brand": "CeraVe",
            "normalized_category": "Cleanser",
            "ingredients": ["Aqua", "Glycerin", "Niacinamide", "Ceramide NP"],
            "image_url": "https://images.openbeautyfacts.org/images/products/333/787/559/7357/front_en.4.400.jpg",
            "url": "https://world.openbeautyfacts.org/product/3337875597357",
            "source": "openbeautyfacts-all",
        }
    ]

    merged = _merge_unique_products(existing, obf_items, "test")
    assert len(merged) == 1
    assert merged[0]["image_url"] == "https://images.openbeautyfacts.org/images/products/333/787/559/7357/front_en.4.400.jpg"
    assert merged[0]["price"] == 1299
