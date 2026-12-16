import json
import sys
from pathlib import Path
from types import SimpleNamespace

BACKEND = Path(__file__).resolve().parents[1]
if str(BACKEND) not in sys.path:
    sys.path.insert(0, str(BACKEND))

from services.gemini_assistant import (  # noqa: E402
    chat_with_skin_assistant,
    enhance_recommendations_with_gemini,
    extract_product_and_ingredients_from_image,
)
from services.ingredient_matcher import build_ingredient_index, match_ingredient  # noqa: E402


class _FakeInteractions:
    def __init__(self, responses):
        self.responses = list(responses)
        self.calls = []

    def create(self, **kwargs):
        self.calls.append(kwargs)
        return self.responses.pop(0)


class _FakeClient:
    def __init__(self, responses):
        self.interactions = _FakeInteractions(responses)


def test_chat_passes_previous_interaction_id_and_catalog_context():
    client = _FakeClient([
        SimpleNamespace(id="int-1", output_text="Niacinamide helps regulate oil and soothe skin."),
        SimpleNamespace(id="int-2", output_text="Yes, pairing it with panthenol works well."),
    ])
    catalog = [
        {
            "id": "5001",
            "name": "Niacinamide Balance Serum",
            "brand": "SkinLab",
            "normalized_category": "Serum",
            "ingredients": ["Aqua", "Niacinamide", "Panthenol", "Glycerin"],
            "url": "https://world.openbeautyfacts.org/product/5001",
        }
    ]
    profile = {"skinType": "oily", "concerns": ["acne"], "allergies": "perfume"}

    first = chat_with_skin_assistant(
        "Tell me about Niacinamide Balance Serum",
        skin_profile=profile,
        product_database=catalog,
        client=client,
    )
    assert first["ai_powered"] is True
    assert first["interaction_id"] == "int-1"
    assert first["suggested_products"][0]["id"] == "5001"
    assert "previous_interaction_id" not in client.interactions.calls[0]
    assert client.interactions.calls[0]["generation_config"]["thinking_level"] == "minimal"
    assert "oily" in client.interactions.calls[0]["system_instruction"]

    second = chat_with_skin_assistant(
        "Can I layer it with panthenol?",
        previous_interaction_id=first["interaction_id"],
        skin_profile=profile,
        product_database=catalog,
        client=client,
    )
    assert second["interaction_id"] == "int-2"
    assert client.interactions.calls[1]["previous_interaction_id"] == "int-1"


def test_chat_graceful_fallback_without_api_key(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.setattr("services.gemini_assistant._create_genai_client", lambda: None)

    result = chat_with_skin_assistant(
        "What ingredients help with acne?",
        skin_profile={"skinType": "oily", "allergies": "fragrance"},
    )
    assert result["ai_powered"] is False
    assert result["interaction_id"] is None
    assert "Salicylic Acid" in result["reply"]


def test_enhance_recommendations_reranks_only_safe_candidates():
    candidates = [
        {
            "product_id": "p1",
            "product_name": "Basic Gel",
            "brand": "BrandA",
            "category": "Moisturizer",
            "score": 40,
            "ingredients": ["Aqua", "Glycerin"],
        },
        {
            "product_id": "p2",
            "product_name": "Barrier Cream",
            "brand": "BrandB",
            "category": "Moisturizer",
            "score": 38,
            "ingredients": ["Aqua", "Ceramide NP", "Panthenol"],
        },
    ]
    structured_payload = json.dumps({
        "ai_routine_summary": "Barrier Cream is ideal for evening barrier support.",
        "reranked": [
            {
                "product_id": "p2",
                "ai_note": "Contains ceramides and panthenol to calm sensitive skin.",
                "routine_tip": "Apply on damp skin in the evening.",
            },
            {
                "product_id": "unknown-hallucinated-id",
                "ai_note": "Should be ignored.",
                "routine_tip": "Should be ignored.",
            },
        ],
    })
    client = _FakeClient([SimpleNamespace(id="int-r1", output_text=structured_payload)])

    enhanced, summary = enhance_recommendations_with_gemini(
        skin_profile={"skin_type": "sensitive", "concerns": ["skin barrier"]},
        analyzed_ingredients=[{"input": "Glycerin", "matched_name": "Glycerin", "functions": ["Humectant"]}],
        recommendations=candidates,
        top_n=2,
        client=client,
    )

    assert summary == "Barrier Cream is ideal for evening barrier support."
    assert [item["product_id"] for item in enhanced] == ["p2", "p1"]
    assert enhanced[0]["ai_note"] == "Contains ceramides and panthenol to calm sensitive skin."
    assert enhanced[0]["routine_tip"] == "Apply on damp skin in the evening."


def test_extract_product_and_ingredients_from_image_identifies_product():
    payload = json.dumps({
        "product_name": "Salicylic Acid & Green Tea Face Wash",
        "brand": "DermaCare",
        "category": "Cleanser",
        "ingredients": ["Aloe Vera Juice", "Salicylic Acid", "Centella Asiatica Extract", "Green Tea Extract"],
        "raw_text": "DermaCare Salicylic Acid Face Wash. Ingredients: Aloe Vera Juice, Salicylic Acid, Cica Extract, Green Tea Extract.",
    })
    client = _FakeClient([SimpleNamespace(id="int-img1", output_text=payload)])

    result = extract_product_and_ingredients_from_image(
        b"\xff\xd8\xff\xe0fake-jpeg-bytes",
        mime_type="image/jpeg",
        client=client,
    )
    assert result is not None
    assert result["brand"] == "DermaCare"
    assert result["product_name"] == "Salicylic Acid & Green Tea Face Wash"
    assert result["category"] == "Cleanser"
    assert result["ingredients"] == [
        "Aloe Vera Juice",
        "Salicylic Acid",
        "Centella Asiatica Extract",
        "Green Tea Extract",
    ]
    assert client.interactions.calls[0]["input"][1]["type"] == "image"


def test_ingredient_matcher_blocks_warnings_and_false_partial_matches():
    db = [
        {"ingredient_id": 1, "name": "Aloe Barbadensis Leaf Juice", "aliases": ["Aloe Vera Juice"]},
        {"ingredient_id": 2, "name": "Acetobacter/Saccharomyces/(Aronia Melanocarpa/Pyrus Serotina) Fruit Juice Extract Ferment Filtrate", "aliases": []},
        {"ingredient_id": 3, "name": "Camellia Sinensis Leaf Extract", "aliases": ["Green Tea Extract"]},
        {"ingredient_id": 4, "name": "(Angelica Acutiloba/Paeonia Lactiflora/Rehmannia Glutinosa) Root/Cnidium Officinale Rhizome Extract", "aliases": []},
        {"ingredient_id": 5, "name": 'Alpha Arbutin Radiance Clay Face Mask"', "aliases": []},
    ]
    index = build_ingredient_index(db)

    warning_match = match_ingredient(
        "forexternal use only store ina cool dryflee face met maqe india adoress of the",
        index=index,
    )
    assert warning_match["matched"] is None
    assert warning_match["status"] == "unknown"

    aloe_match = match_ingredient("alog vera juice", index=index)
    assert aloe_match["matched"]["ingredient_id"] == 1

    tea_match = match_ingredient("creen tea extract", index=index)
    assert tea_match["matched"]["ingredient_id"] == 3


def test_chat_extracts_product_keywords_from_conversational_query(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.setattr("services.gemini_assistant._create_genai_client", lambda: None)

    catalog = [
        {
            "id": "6001",
            "name": "Niacinamide 10% + Zinc 1% Face Serum",
            "brand": "Minimalist",
            "normalized_category": "Serum",
            "ingredients": ["Aqua", "Niacinamide", "Zinc PCA", "Glycerin"],
            "price": 599,
            "url": "https://world.openbeautyfacts.org/product/6001",
        }
    ]
    res = chat_with_skin_assistant(
        "i wanna buy a niacinimade serum which brand is good",
        skin_profile={"skinType": "oily"},
        product_database=catalog,
    )
    assert len(res["suggested_products"]) == 1
    assert res["suggested_products"][0]["brand"] == "Minimalist"
    assert "Minimalist" in res["reply"]


def test_search_product_on_web_with_gemini_uses_google_search_tool(monkeypatch):
    from services.gemini_assistant import search_product_on_web_with_gemini

    payload = json.dumps({
        "products": [
            {
                "name": "Rice Water & Niacinamide Moisturizer",
                "brand": "Deconstruct",
                "category": "Moisturizer",
                "ingredients": ["Aqua", "Niacinamide", "Oryza Sativa Extract", "Glycerin"],
                "price_inr": 349,
                "image_url": None,
                "product_url": None,
            }
        ]
    })
    annotation = SimpleNamespace(url="https://thedeconstruct.in/rice-water")
    block = SimpleNamespace(type="text", annotations=[annotation])
    step = SimpleNamespace(type="model_output", content=[block])
    fake_interaction = SimpleNamespace(id="web-1", output_text=payload, steps=[step])
    client = _FakeClient([fake_interaction])

    result = search_product_on_web_with_gemini("deconstruct rice water moisturizer", client=client)
    assert result["ai_powered"] is True
    assert len(result["products"]) == 1
    prod = result["products"][0]
    assert prod["brand"] == "Deconstruct"
    assert prod["source"] == "gemini-web"
    assert prod["price"] == 349.0
    assert prod["url"] == "https://thedeconstruct.in/rice-water"
    assert client.interactions.calls[0]["tools"] == [{"type": "google_search"}]

    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.setattr("services.gemini_assistant._create_genai_client", lambda: None)
    fallback = search_product_on_web_with_gemini("unknown moisturizer")
    assert fallback["products"] == []
    assert fallback["ai_powered"] is False
