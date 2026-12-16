
import json
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, File, HTTPException, Query, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from services.allergen_components import build_ingredient_metadata_index
from services.category_predictor import IngredientCategoryPredictor
from services.gemini_assistant import (
    chat_with_skin_assistant,
    compare_products_with_gemini,
    enhance_recommendations_with_gemini,
    get_gemini_status,
    search_product_on_web_with_gemini,
)
from services.ingredient_analysis import analyze_ingredients
from services.ingredient_matcher import build_ingredient_index
from services.openbeautyfacts_products import (
    merge_all_openbeautyfacts_products,
    merge_india_products,
)
from services.product_catalog import (
    IngredientSimilarityIndex,
    find_similar_products_by_ingredients,
    get_top_shop_products,
    merge_curated_products,
    prepare_search_catalog,
    search_catalog_products,
)
from services.product_function_analyzer import (
    derive_dataset_benefits,
    summarize_product_functions,
)
from services.recommendation_engine import (
    prepare_recommendation_catalog,
    recommend_products,
)
from services.routine_checker import (
    check_routine_conflicts,
    compare_two_products,
)


# ==========================================
# CREATE FASTAPI APPLICATION
# ==========================================

app = FastAPI(
    title="SkinSafe AI API",
    description="Ingredient analysis and personalized skincare recommendations",
    version="1.0.0"
)


# ==========================================
# CORS CONFIGURATION
# ==========================================

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ==========================================
# BASE DIRECTORY
# ==========================================

BASE_DIR = Path(__file__).resolve().parent


# ==========================================
# LOAD INGREDIENT DATABASE
# ==========================================

INGREDIENT_PATH = (
    BASE_DIR / "data" / "matching_ingredients.json"
)

with open(INGREDIENT_PATH, "r", encoding="utf-8") as file:
    ingredient_database = json.load(file)

print("Ingredient database loaded successfully!")
print("Total ingredients:", len(ingredient_database))


# ==========================================
# LOAD CLEAN PRODUCT DATABASE
# ==========================================

PRODUCT_PATH = (
    BASE_DIR / "data" / "clean_products.json"
)

with open(PRODUCT_PATH, "r", encoding="utf-8") as file:
    product_database = json.load(file)

product_database = merge_india_products(product_database)
product_database = merge_curated_products(product_database)
product_database = merge_all_openbeautyfacts_products(product_database)
prepare_recommendation_catalog(product_database)
prepare_search_catalog(product_database)
print("Clean product database loaded successfully!")
print("Total products:", len(product_database))

category_predictor = IngredientCategoryPredictor(
    product_database,
    ingredient_database=ingredient_database,
)
ingredient_index = build_ingredient_index(ingredient_database)
ingredient_metadata_index = build_ingredient_metadata_index(ingredient_database)
similarity_index = IngredientSimilarityIndex(product_database)


# ==========================================
# REQUEST MODEL
# ==========================================

class AnalysisRequest(BaseModel):

    ingredients: list[str]

    skin_type: str

    concerns: list[str] = []

    allergies: list[str] = []

    avoid_ingredients: list[str] = []

    sensitive: bool = False

    category: Optional[str] = None

    preferred_categories: list[str] = []

    fragrance_free: bool = False

    max_budget: Optional[float] = None

    top_n: int = Field(default=6, ge=1, le=20)


# ==========================================
# ROOT ENDPOINT
# ==========================================

@app.get("/")
def home():

    return {
        "message": "Welcome to SkinSafe AI API",
        "status": "running",
        "total_ingredients": len(ingredient_database),
        "total_products": len(product_database)
    }


class CategoryPredictionRequest(BaseModel):

    ingredients: list[str] = []

    raw_text: str = ""


@app.post("/predict-category")
def predict_category(request: CategoryPredictionRequest):
    return category_predictor.predict(
        ingredients=request.ingredients,
        raw_text=request.raw_text,
    )


@app.get("/products/search")
def search_products(q: str = Query(..., min_length=3, max_length=120)):
    return {"products": search_catalog_products(product_database, q)}


@app.get("/products/web-search")
def search_web_products(q: str = Query(..., min_length=3, max_length=120)):
    try:
        return search_product_on_web_with_gemini(q)
    except ValueError as err:
        raise HTTPException(status_code=400, detail=str(err)) from err


@app.get("/shop/products")
def shop_products(
    category: Optional[str] = None,
    skin_type: str = "",
    concerns: str = "",
    allergies: str = "",
    avoid_ingredients: str = "",
    max_budget: Optional[float] = None,
    q: str = "",
    limit: int = Query(default=18, ge=1, le=36),
):
    split_csv = lambda raw: [part.strip() for part in str(raw or "").split(",") if part.strip()]
    items = get_top_shop_products(
        product_database,
        metadata_index=ingredient_metadata_index,
        category=category,
        skin_type=skin_type,
        concerns=split_csv(concerns),
        allergies=split_csv(allergies),
        avoid_ingredients=split_csv(avoid_ingredients),
        max_budget=max_budget,
        query=q,
        limit=limit,
    )
    return {"products": items}


# ==========================================
# ANALYSIS ENDPOINT
# ==========================================

@app.post("/analyze")
def analyze_product(request: AnalysisRequest):

    # Prepare user skin profile
    skin_profile = {
        "skin_type": request.skin_type,
        "skin_concerns": request.concerns,
        "concerns": request.concerns,
        "allergies": request.allergies,
        "avoid_list": request.avoid_ingredients,
        "avoid_ingredients": request.avoid_ingredients,
        "sensitive": request.sensitive,
        "category": request.category or "",
        "preferred_categories": request.preferred_categories,
        "fragrance_free": request.fragrance_free,
        "max_budget": request.max_budget,
    }

    # Ingredient analysis (reuse prebuilt ingredient_index)
    analysis_results = analyze_ingredients(
        request.ingredients,
        ingredient_database,
        skin_profile,
        ingredient_index=ingredient_index,
    )

    # Product-level function identification using CosIng-enriched ingredients
    product_function_summary = summarize_product_functions(analysis_results)

    # Closest matching products in Open Beauty Facts / catalog by ingredient similarity
    similar_products = find_similar_products_by_ingredients(
        request.ingredients,
        products=product_database,
        top_n=5,
        similarity_index=similarity_index,
        analyzed_ingredients=analysis_results,
    )

    # Dataset + ingredient-derived benefits
    dataset_benefits = derive_dataset_benefits(
        analysis_results,
        similar_products=similar_products,
        product_function_summary=product_function_summary,
    )

    # Real product recommendations (fast deterministic scoring; exclude the exact scanned product if identified)
    identical_ids = {
        str(match.get("product_id"))
        for match in similar_products
        if match.get("product_id") is not None and (match.get("similarity") or 0) >= 85
    }
    raw_recommendations = recommend_products(
        skin_profile=skin_profile,
        analyzed_ingredients=analysis_results,
        products=product_database,
        top_n=request.top_n + len(identical_ids),
        metadata_index=ingredient_metadata_index,
    )
    distinct_recommendations = [
        rec for rec in raw_recommendations
        if str(rec.get("product_id")) not in identical_ids
    ]
    recommendations = (
        distinct_recommendations[:request.top_n]
        if distinct_recommendations
        else raw_recommendations[:request.top_n]
    )

    harmful_substances = [
        {
            "ingredient": item.get("matched_name") or item.get("input"),
            "categories": item.get("harmful_categories") or [],
            "reasons": item.get("harmful_reasons") or [],
        }
        for item in analysis_results
        if item.get("harmful_substance")
    ]

    return {
        "ingredient_analysis": analysis_results,
        "product_function_summary": product_function_summary,
        "dataset_benefits": dataset_benefits,
        "similar_products": similar_products,
        "harmful_substances": harmful_substances,
        "recommendations": recommendations,
        "ai_routine_summary": None,
    }


class EnhanceRecommendationsRequest(BaseModel):

    skin_profile: dict = {}

    analyzed_ingredients: list[dict] = []

    recommendations: list[dict] = []

    top_n: int = Field(default=9, ge=1, le=20)


@app.post("/recommendations/enhance")
def enhance_recommendations(request: EnhanceRecommendationsRequest):
    enhanced, summary = enhance_recommendations_with_gemini(
        skin_profile=request.skin_profile,
        analyzed_ingredients=request.analyzed_ingredients,
        recommendations=request.recommendations,
        top_n=request.top_n,
    )
    return {
        "recommendations": enhanced,
        "ai_routine_summary": summary,
    }


class ChatRequest(BaseModel):

    message: str = Field(..., min_length=1, max_length=2000)

    previous_interaction_id: Optional[str] = None

    skin_profile: Optional[dict] = None

    analysis_context: Optional[dict] = None


@app.get("/chat/status")
def chat_status():
    return get_gemini_status()


@app.post("/chat")
def skin_chat(request: ChatRequest):
    try:
        return chat_with_skin_assistant(
            message=request.message,
            previous_interaction_id=request.previous_interaction_id,
            skin_profile=request.skin_profile,
            analysis_context=request.analysis_context,
            product_database=product_database,
        )
    except ValueError as err:
        raise HTTPException(status_code=400, detail=str(err)) from err


class RoutineCheckRequest(BaseModel):

    am_products: list[dict] = []

    pm_products: list[dict] = []

    skin_profile: Optional[dict] = None


@app.post("/routine/check")
def routine_check(request: RoutineCheckRequest):
    return check_routine_conflicts(
        am_products=request.am_products,
        pm_products=request.pm_products,
        skin_profile=request.skin_profile,
    )


class CompareProductsRequest(BaseModel):

    products: list[dict] = Field(..., min_length=2, max_length=2)

    skin_profile: Optional[dict] = None

    comparison_summary: Optional[str] = None


@app.post("/compare")
def compare_products(request: CompareProductsRequest):
    try:
        return compare_two_products(
            products=request.products,
            skin_profile=request.skin_profile,
            ingredient_database=ingredient_database,
            ingredient_index=ingredient_index,
        )
    except ValueError as err:
        raise HTTPException(status_code=400, detail=str(err)) from err


@app.post("/compare/ai")
def compare_products_ai(request: CompareProductsRequest):
    try:
        return compare_products_with_gemini(
            products=request.products,
            skin_profile=request.skin_profile,
            comparison_summary=request.comparison_summary,
        )
    except ValueError as err:
        raise HTTPException(status_code=400, detail=str(err)) from err


# ==========================================
# OCR ENDPOINTS (SHARED WITH APP.MAIN)
# ==========================================

try:
    from app.main import (
        run_ocr as _app_run_ocr,
        upload as _app_upload,
        upload_and_ocr as _app_upload_and_ocr,
    )

    app.add_api_route("/upload", _app_upload, methods=["POST"])
    app.add_api_route("/ocr/{image_id}", _app_run_ocr, methods=["POST"])
    app.add_api_route("/ocr", _app_upload_and_ocr, methods=["POST"])
    OCR_AVAILABLE = True
except ImportError as ocr_import_error:
    OCR_AVAILABLE = False
    _OCR_IMPORT_ERROR = str(ocr_import_error)

    @app.post("/upload")
    async def upload_unavailable(file: UploadFile = File(...)):
        raise HTTPException(
            status_code=503,
            detail=f"OCR dependencies are not installed on this server: {_OCR_IMPORT_ERROR}",
        )

    @app.post("/ocr/{image_id}")
    def ocr_by_id_unavailable(image_id: str):
        raise HTTPException(
            status_code=503,
            detail=f"OCR dependencies are not installed on this server: {_OCR_IMPORT_ERROR}",
        )

    @app.post("/ocr")
    async def ocr_unavailable(file: UploadFile = File(...)):
        raise HTTPException(
            status_code=503,
            detail=f"OCR dependencies are not installed on this server: {_OCR_IMPORT_ERROR}",
        )


# ==========================================
# HEALTH CHECK ENDPOINT
# ==========================================

@app.get("/health")
def health_check():

    return {
        "status": "healthy",
        "ocr_available": OCR_AVAILABLE,
        "gemini_configured": get_gemini_status()["configured"],
        "ingredient_database": len(ingredient_database),
        "product_database": len(product_database)
    }
