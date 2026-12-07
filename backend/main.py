
import json
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from services.ingredient_analysis import analyze_ingredients
from services.recommendation_engine import recommend_products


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

print("Clean product database loaded successfully!")
print("Total products:", len(product_database))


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

    # Ingredient analysis
    analysis_results = analyze_ingredients(
        request.ingredients,
        ingredient_database,
        skin_profile
    )

    # Real product recommendations
    recommendations = recommend_products(
        skin_profile=skin_profile,
        analyzed_ingredients=analysis_results,
        products=product_database,
        top_n=request.top_n
    )

    return {
        "ingredient_analysis": analysis_results,
        "recommendations": recommendations
    }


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
        "ingredient_database": len(ingredient_database),
        "product_database": len(product_database)
    }
