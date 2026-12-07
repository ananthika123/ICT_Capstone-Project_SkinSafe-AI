
import json
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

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
        "sensitive": request.sensitive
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
        top_n=3
    )

    return {
        "ingredient_analysis": analysis_results,
        "recommendations": recommendations
    }


# ==========================================
# HEALTH CHECK ENDPOINT
# ==========================================

@app.get("/health")
def health_check():

    return {
        "status": "healthy",
        "ingredient_database": len(ingredient_database),
        "product_database": len(product_database)
    }
