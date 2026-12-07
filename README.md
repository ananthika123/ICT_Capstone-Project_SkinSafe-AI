# SkinSafe AI

## AI-Based Personalised Cosmetic Ingredient Analysis & Product Recommendation System

### About the Project
SkinSafe AI is an AI-powered application designed to help users understand cosmetic product ingredients based on their individual skin profiles, preferences, sensitivities, and concerns.

Users can upload a product ingredient-label image. The system extracts ingredient text using OCR, matches the ingredients with a database, analyses them based on the user's profile, and provides alternative product recommendations.

### Key Features
- Skin profile creation
- Cosmetic ingredient extraction from images
- OCR using EasyOCR
- Image preprocessing using OpenCV
- Ingredient matching using RapidFuzz
- Personalised ingredient analysis
- Allergy and avoid-list conflict checking
- Alternative skincare product recommendations
- Budget and product-category filtering
- Explainable recommendations

### Technology Stack
- Frontend: React, Tailwind CSS
- Backend: FastAPI
- Programming Language: Python
- Image Processing: OpenCV
- OCR: EasyOCR
- Data Processing: Pandas, NumPy
- Ingredient Matching: RapidFuzz
- Database: CSV initially, SQLite if needed
- Version Control: GitHub

### Project Structure
```text
SkinSafe-AI/
├── abstract/
├── dataset/
│   ├── raw/
│   ├── processed/
│   └── final/
├── documentation/
├── frontend/
├── backend/
│   ├── app/          # OpenCV + EasyOCR pipeline (/upload, /ocr)
│   ├── data/         # Cleaned ingredient/product JSON & SQLite DB
│   ├── database/     # Dataset cleaning, validation & DB scripts
│   ├── services/     # RapidFuzz matching, analysis & recommendations
│   ├── tests/
│   └── main.py       # Unified FastAPI server (/analyze, /ocr, /upload, /health)
├── notebook/
├── README.md
└── .gitignore
```

### Running Locally

#### 1. Backend (FastAPI)
```bash
cd backend
pip install -r requirements.txt
uvicorn main:app --reload
```
The unified API runs at `http://127.0.0.1:8000` and provides `/health`, `/upload`, `/ocr`, `/ocr/{image_id}`, and `/analyze`.

#### 2. Frontend (React + Vite)
```bash
cd frontend
npm install
npm run dev
```
Configure `frontend/.env` with `VITE_SUPABASE_URL` and `VITE_SUPABASE_ANON_KEY` before running.

### Team Work
- Member 1: Dataset & Database
- Member 2: Image Processing & OCR
- Member 3: Ingredient Matching & Personalised Analysis
- Member 4: Frontend & Recommendation System

### Disclaimer
SkinSafe AI is an informational tool. It does not provide medical advice, diagnose skin conditions, or guarantee that a cosmetic product is safe for every user.

### Project Status
Integrated end-to-end across dataset, OCR, ingredient analysis, recommendation engine, and React frontend.
