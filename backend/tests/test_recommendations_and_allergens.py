import json
import sys
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[1]
if str(BACKEND) not in sys.path:
    sys.path.insert(0, str(BACKEND))

from services.category_predictor import IngredientCategoryPredictor  # noqa: E402
from services.ingredient_analysis import analyze_ingredients  # noqa: E402
from services.recommendation_engine import (  # noqa: E402
    find_allergy_conflicts,
    recommend_products,
)

DATA_DIR = BACKEND / "data"
with open(DATA_DIR / "matching_ingredients.json", "r", encoding="utf-8") as _f:
    INGREDIENT_DB = json.load(_f)
with open(DATA_DIR / "clean_products.json", "r", encoding="utf-8") as _f:
    PRODUCT_DB = json.load(_f)

CATEGORY_PREDICTOR = IngredientCategoryPredictor(
    PRODUCT_DB,
    ingredient_database=INGREDIENT_DB,
)


def test_minimalist_serums_predict_serum_not_cleanser():
    serums = [
        [
            "Aqua", "Niacinamide", "Pentylene Glycol", "Dimethyl Isosorbide",
            "Propanediol", "Zinc PCA", "Acetyl Glucosamine",
            "Tamarindus Indica Seed Gum", "Xanthan Gum", "Phenoxyethanol",
            "Ethylhexylglycerin",
        ],
        [
            "Aqua", "Propanediol", "Dimethyl Isosorbide", "Salicylic Acid",
            "Cocamidopropyl Dimethylamine", "Epigallocatechin Gallatyl Glucoside",
            "Gallyl Glucoside", "Propyl Gallate", "Sodium Hydroxide",
            "Phenoxyethanol", "Ethylhexylglycerin", "Xanthan Gum",
        ],
        [
            "Aqua", "Dimethyl Isosorbide", "Alpha-Arbutin", "Propanediol",
            "Butylene Glycol", "Sodium Hyaluronate", "Lactic Acid",
            "Xanthan Gum", "Phenoxyethanol", "Ethylhexylglycerin",
        ],
        [
            "Aqua", "Sodium Hyaluronate", "Panthenol", "Pentylene Glycol",
            "Propanediol", "Glycerin", "Hydrolyzed Hyaluronic Acid",
            "Xanthan Gum", "Phenoxyethanol",
        ],
    ]
    for ingredients in serums:
        result = CATEGORY_PREDICTOR.predict(ingredients)
        assert result["category"] == "Serum", f"Got {result} for {ingredients}"


def test_cleanser_and_sunscreen_signatures_still_work():
    cleanser = CATEGORY_PREDICTOR.predict(
        ["Aqua", "Cocamidopropyl Betaine", "Sodium Laureth Sulfate", "Glycerin"]
    )
    assert cleanser["category"] == "Cleanser"

    sunscreen = CATEGORY_PREDICTOR.predict(
        ["Aqua", "Avobenzone", "Octocrylene", "Glycerin", "Xanthan Gum"]
    )
    assert sunscreen["category"] == "Sunscreen"


def test_serum_recommendations_only_return_serums_and_exclude_soap_foundation_makeup():
    serum_ingredients = [
        "Aqua", "Niacinamide", "Pentylene Glycol", "Propanediol",
        "Zinc PCA", "Xanthan Gum", "Phenoxyethanol",
    ]
    profile = {
        "skin_type": "oily",
        "concerns": ["acne", "oiliness"],
        "allergies": ["perfume"],
        "avoid_ingredients": [],
        "category": "Serum",
    }
    analyzed = analyze_ingredients(serum_ingredients, INGREDIENT_DB, profile)
    recs = recommend_products(
        skin_profile=profile,
        analyzed_ingredients=analyzed,
        products=PRODUCT_DB,
        top_n=10,
        ingredient_database=INGREDIENT_DB,
    )
    assert len(recs) > 0
    for rec in recs:
        assert rec["category"] == "Serum"
        name_l = rec["product_name"].lower()
        assert "foundation" not in name_l
        assert "soap" not in name_l
        assert "primer" not in name_l


def test_any_category_leave_on_excludes_cleansers_makeup_soap_body_care():
    serum_ingredients = [
        "Aqua", "Niacinamide", "Glycerin", "Xanthan Gum", "Phenoxyethanol",
    ]
    profile = {
        "skin_type": "oily",
        "concerns": ["acne"],
        "allergies": [],
        "avoid_ingredients": [],
        "category": "",
    }
    analyzed = analyze_ingredients(serum_ingredients, INGREDIENT_DB, profile)
    recs = recommend_products(
        skin_profile=profile,
        analyzed_ingredients=analyzed,
        products=PRODUCT_DB,
        top_n=12,
        ingredient_database=INGREDIENT_DB,
    )
    assert len(recs) > 0
    excluded_categories = {"Cleanser", "Exfoliator", "Makeup", "Body Care", "Lip Care", "Hand & Foot Care", "Other"}
    for rec in recs:
        assert rec["category"] not in excluded_categories


def test_perfume_allergy_catches_lavender_essential_oils_and_fragrance_allergens():
    profile = {
        "skin_type": "sensitive",
        "skin_concerns": ["sensitivity"],
        "allergies": ["perfume"],
        "avoid_list": [],
        "sensitive": True,
    }
    ingredients = [
        "Aqua",
        "Niacinamide",
        "Glycerin",
        "Salicylic Acid",
        "Tocopherol",
        "Lavender",
        "Lavender Oil",
        "Lavandula Angustifolia (Lavender) Oil",
        "Lavandula Angustifolia Flower Extract",
        "Linalool",
        "Limonene",
        "Bergamot Oil",
        "Tea Tree Oil",
        "Parfum",
        "Unknown Lavender Fragrance Blend",
    ]
    results = analyze_ingredients(ingredients, INGREDIENT_DB, profile)
    by_input = {r["input"]: r for r in results}

    for safe_name in ["Aqua", "Niacinamide", "Glycerin", "Salicylic Acid", "Tocopherol"]:
        assert by_input[safe_name]["allergy_conflict"] is False, f"{safe_name} should not trigger perfume allergy"

    for risky_name in [
        "Lavender",
        "Lavender Oil",
        "Lavandula Angustifolia (Lavender) Oil",
        "Lavandula Angustifolia Flower Extract",
        "Linalool",
        "Limonene",
        "Bergamot Oil",
        "Tea Tree Oil",
        "Parfum",
        "Unknown Lavender Fragrance Blend",
    ]:
        assert by_input[risky_name]["allergy_conflict"] is True, f"{risky_name} should trigger perfume allergy"
        assert len(by_input[risky_name].get("conflict_reasons") or []) > 0


def test_linalool_allergy_catches_lavender_and_alcohol_ignores_fatty_alcohol():
    profile = {
        "skin_type": "sensitive",
        "skin_concerns": ["sensitivity"],
        "allergies": ["linalool", "alcohol"],
        "avoid_list": [],
    }
    results = analyze_ingredients(
        ["Lavender Oil", "Cetyl Alcohol", "Alcohol Denat."],
        INGREDIENT_DB,
        profile,
    )
    by_input = {r["input"]: r for r in results}
    assert by_input["Lavender Oil"]["allergy_conflict"] is True
    assert by_input["Cetyl Alcohol"]["allergy_conflict"] is False
    assert by_input["Alcohol Denat."]["allergy_conflict"] is True


def test_recommendations_exclude_hidden_perfume_components_like_lavender_and_linalool():
    profile = {
        "skin_type": "sensitive",
        "concerns": ["skin barrier"],
        "allergies": ["perfume"],
        "avoid_ingredients": [],
        "category": "Serum",
    }
    recs = recommend_products(
        skin_profile=profile,
        analyzed_ingredients=[],
        products=PRODUCT_DB,
        top_n=20,
        ingredient_database=INGREDIENT_DB,
    )
    assert len(recs) > 0
    for rec in recs:
        conflicts = find_allergy_conflicts(set(rec["ingredients"]), {"perfume"})
        assert not conflicts, f"{rec['product_name']} leaked hidden perfume ingredients: {conflicts}"


def test_recommendations_rank_relevant_active_serums_first():
    niacinamide_profile = {
        "skin_type": "oily",
        "concerns": ["acne", "oiliness"],
        "allergies": ["perfume"],
        "avoid_ingredients": [],
        "category": "Serum",
    }
    analyzed = analyze_ingredients(
        ["Aqua", "Niacinamide", "Pentylene Glycol", "Zinc PCA", "Xanthan Gum", "Phenoxyethanol"],
        INGREDIENT_DB,
        niacinamide_profile,
    )
    recs = recommend_products(
        skin_profile=niacinamide_profile,
        analyzed_ingredients=analyzed,
        products=PRODUCT_DB,
        top_n=5,
        ingredient_database=INGREDIENT_DB,
    )
    assert len(recs) >= 3
    assert "niacinamide" in recs[0]["product_name"].lower() or "niacinamide" in recs[0]["ingredients"]
    assert any("Shares key actives: niacinamide" in r for r in recs[0]["reasons"])

    arbutin_profile = {
        "skin_type": "combination",
        "concerns": ["pigmentation", "dark spots"],
        "allergies": ["perfume"],
        "avoid_ingredients": [],
        "category": "Serum",
    }
    arbutin_analyzed = analyze_ingredients(
        ["Aqua", "Alpha-Arbutin", "Sodium Hyaluronate", "Lactic Acid", "Xanthan Gum"],
        INGREDIENT_DB,
        arbutin_profile,
    )
    arbutin_recs = recommend_products(
        skin_profile=arbutin_profile,
        analyzed_ingredients=arbutin_analyzed,
        products=PRODUCT_DB,
        top_n=5,
        ingredient_database=INGREDIENT_DB,
    )
    assert any("alpha arbutin" in r["product_name"].lower() for r in arbutin_recs[:3])


def test_harmful_substance_flagged_and_safer_alternatives_recommended():
    profile = {
        "skin_type": "normal",
        "concerns": ["dryness"],
        "allergies": [],
        "avoid_ingredients": [],
        "category": "Moisturizer",
    }
    analyzed = analyze_ingredients(
        ["Aqua", "Glycerin", "Propylparaben", "DMDM Hydantoin"],
        INGREDIENT_DB,
        profile,
    )
    by_input = {r["input"]: r for r in analyzed}
    assert by_input["Propylparaben"]["harmful_substance"] is True
    assert "Parabens" in by_input["Propylparaben"]["harmful_categories"]
    assert by_input["DMDM Hydantoin"]["harmful_substance"] is True
    assert "Formaldehyde / Formaldehyde Releaser" in by_input["DMDM Hydantoin"]["harmful_categories"]

    catalog = [
        {
            "id": "harm-1",
            "name": "Paraben Cream",
            "brand": "OldBrand",
            "normalized_category": "Moisturizer",
            "ingredients": ["Aqua", "Glycerin", "Propylparaben", "Methylparaben"],
            "concerns": ["dryness"],
        },
        {
            "id": "harm-2",
            "name": "Triclosan Wash",
            "brand": "OldBrand",
            "normalized_category": "Moisturizer",
            "ingredients": ["Aqua", "Glycerin", "Triclosan"],
            "concerns": ["dryness"],
        },
        {
            "id": "safe-1",
            "name": "Ceramide Barrier Cream",
            "brand": "CleanBrand",
            "normalized_category": "Moisturizer",
            "ingredients": ["Aqua", "Glycerin", "Ceramide NP", "Panthenol"],
            "concerns": ["dryness"],
        },
    ]

    recs = recommend_products(
        skin_profile=profile,
        analyzed_ingredients=analyzed,
        products=catalog,
        top_n=5,
        ingredient_database=INGREDIENT_DB,
    )
    assert [r["product_id"] for r in recs] == ["safe-1"]
    assert recs[0]["is_safer_alternative"] is True
    assert any("Safer alternative" in reason for reason in recs[0]["reasons"])
