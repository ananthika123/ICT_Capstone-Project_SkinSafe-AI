import sys
from pathlib import Path

from fastapi.testclient import TestClient

BACKEND = Path(__file__).resolve().parents[1]
if str(BACKEND) not in sys.path:
    sys.path.insert(0, str(BACKEND))

from main import app  # noqa: E402
from services.routine_checker import check_routine_conflicts, compare_two_products  # noqa: E402

client = TestClient(app)


def test_routine_detects_retinol_plus_salicylic_and_am_retinoid():
    am_items = [
        {
            "product_id": "p-ret",
            "product_name": "Retinol 0.3% Serum",
            "category": "Serum",
            "ingredients": ["Squalane", "Retinol", "Tocopherol"],
        },
        {
            "product_id": "p-bha",
            "product_name": "Salicylic Acid 2% Cleanser",
            "category": "Cleanser",
            "ingredients": ["Aqua", "Salicylic Acid", "Glycerin"],
        },
    ]
    pm_items = [
        {
            "product_id": "p-moist",
            "product_name": "Barrier Moisturizer",
            "category": "Moisturizer",
            "ingredients": ["Aqua", "Glycerin", "Ceramide NP", "Panthenol"],
        }
    ]
    report = check_routine_conflicts(
        am_products=am_items,
        pm_products=pm_items,
        skin_profile={"skinType": "sensitive", "sensitivity": "Yes"},
    )
    assert report["overall_status"] == "Conflicts detected"
    assert report["am"]["is_compatible"] is False
    titles = " | ".join(c["title"] for c in report["am"]["conflicts"])
    assert "Retinoid + Exfoliating Acid" in titles
    assert "Morning (AM)" in titles
    assert report["pm"]["is_compatible"] is True


def test_routine_detects_benzoyl_peroxide_conflicts_and_allergies():
    report = check_routine_conflicts(
        am_products=[
            {
                "product_id": "vitc",
                "product_name": "L-Ascorbic 15%",
                "category": "Serum",
                "ingredients": ["Aqua", "Ascorbic Acid"],
            },
            {
                "product_id": "bp",
                "product_name": "Benzoyl Peroxide Gel",
                "category": "Cleanser",
                "ingredients": ["Aqua", "Benzoyl Peroxide", "Lavandula Angustifolia Oil"],
            },
        ],
        pm_products=[],
        skin_profile={"allergies": "perfume"},
    )
    titles = " | ".join(c["title"] for c in report["am"]["conflicts"])
    assert "Benzoyl Peroxide + Vitamin C" in titles
    assert "Profile flag in Benzoyl Peroxide Gel" in titles


def test_compare_two_products_picks_safer_allergy_free_winner():
    sample_db = [
        {
            "ingredient_id": 1,
            "name": "Niacinamide",
            "aliases": [],
            "functions": ["Skin conditioning"],
            "concerns": [],
            "skin_types": ["oily", "sensitive"],
            "avoid_tags": [],
            "fragrance": 0.0,
            "eu_allergen": 0.0,
            "pregnancy_caution": 0.0,
        },
        {
            "ingredient_id": 2,
            "name": "Linalool",
            "aliases": [],
            "functions": ["Fragrance"],
            "concerns": [],
            "skin_types": [],
            "avoid_tags": ["fragrance"],
            "fragrance": 1.0,
            "eu_allergen": 1.0,
            "pregnancy_caution": 0.0,
        },
    ]
    res = compare_two_products(
        products=[
            {
                "product_id": "safe-1",
                "product_name": "Niacinamide Calm Serum",
                "brand": "PureCare",
                "category": "Serum",
                "price": 599,
                "ingredients": ["Aqua", "Niacinamide", "Panthenol", "Glycerin"],
            },
            {
                "product_id": "flagged-2",
                "product_name": "Scented Glow Serum",
                "brand": "Flora",
                "category": "Serum",
                "price": 499,
                "ingredients": ["Aqua", "Niacinamide", "Linalool"],
            },
        ],
        skin_profile={"skinType": "sensitive", "allergies": "perfume"},
        ingredient_database=sample_db,
    )
    assert res["winner_product_id"] == "safe-1"
    assert res["products"][0]["has_serious_flag"] is False
    assert res["products"][1]["has_serious_flag"] is True
    assert "niacinamide" in res["shared_ingredients"]


def test_routine_and_compare_api_endpoints():
    routine_res = client.post(
        "/routine/check",
        json={
            "am_products": [
                {
                    "product_id": "s1",
                    "product_name": "Daily SPF 50",
                    "category": "Sunscreen",
                    "ingredients": ["Aqua", "Zinc Oxide", "Glycerin"],
                }
            ],
            "pm_products": [
                {
                    "product_id": "s2",
                    "product_name": "Retinol Night Serum",
                    "category": "Serum",
                    "ingredients": ["Squalane", "Retinol"],
                }
            ],
            "skin_profile": {"skinType": "combination"},
        },
    )
    assert routine_res.status_code == 200
    assert routine_res.json()["overall_status"] == "Compatible"

    compare_res = client.post(
        "/compare",
        json={
            "products": [
                {
                    "product_id": "c1",
                    "product_name": "Hydrating Cleanser",
                    "category": "Cleanser",
                    "price": 450,
                    "ingredients": ["Aqua", "Glycerin", "Panthenol"],
                },
                {
                    "product_id": "c2",
                    "product_name": "BHA Cleanser",
                    "category": "Cleanser",
                    "price": 550,
                    "ingredients": ["Aqua", "Glycerin", "Salicylic Acid"],
                },
            ],
            "skin_profile": {"skinType": "oily", "concerns": ["acne"]},
        },
    )
    assert compare_res.status_code == 200
    assert len(compare_res.json()["products"]) == 2


def test_compare_products_with_gemini_and_fallback(monkeypatch):
    import json
    from types import SimpleNamespace
    from services.gemini_assistant import compare_products_with_gemini

    products = [
        {"product_id": "a", "product_name": "Niacinamide Serum", "ingredients": ["Aqua", "Niacinamide"]},
        {"product_id": "b", "product_name": "Salicylic Serum", "ingredients": ["Aqua", "Salicylic Acid"]},
    ]

    class _FakeInteractions:
        def create(self, **kwargs):
            return SimpleNamespace(
                id="cmp-1",
                output_text=json.dumps({
                    "ai_summary": "Niacinamide Serum is gentler for daily barrier support.",
                    "product_a_note": "Balances oil gently.",
                    "product_b_note": "Great for clogged pores; start 2-3 nights weekly.",
                    "layering_note": "Can use Niacinamide in AM and Salicylic Acid at PM.",
                }),
            )

    fake_client = SimpleNamespace(interactions=_FakeInteractions())
    ai_res = compare_products_with_gemini(products, {"skinType": "oily"}, client=fake_client)
    assert ai_res["ai_powered"] is True
    assert "Niacinamide" in ai_res["ai_summary"]

    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.setattr("services.gemini_assistant._create_genai_client", lambda: None)
    fb_res = compare_products_with_gemini(products, {"skinType": "oily"})
    assert fb_res["ai_powered"] is False
    assert fb_res["ai_summary"]

    endpoint_res = client.post(
        "/compare/ai",
        json={"products": products, "skin_profile": {"skinType": "oily"}},
    )
    assert endpoint_res.status_code == 200
    assert "ai_summary" in endpoint_res.json()
