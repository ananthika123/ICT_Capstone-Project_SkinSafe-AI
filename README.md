# SkinSafe AI

## AI-Based Personalised Cosmetic Ingredient Analysis & Product Recommendation System

### About the Project
SkinSafe AI is an AI-powered skincare analysis and routine safety platform designed to help users understand cosmetic product ingredients based on their individual skin profiles, preferences, sensitivities, allergies, and concerns.

Users can upload or capture a product label photo, search our merged multi-source catalog (with automatic live Gemini Google Search lookup for unlisted products), or paste an ingredient list manually. The system extracts clean ingredients using a 6-stage OpenCV + EasyOCR + RapidFuzz pipeline, analyzes safety and hidden botanical fragrance allergens, warns against harmful substances, detects AM/PM routine layering conflicts, compares products side by side, and provides explainable, photo-backed safer recommendations.

---

### Key Features
- **Personalized Skin Profile & Cloud Sync:** Save skin type, sensitivity, concerns, allergies, avoid-list, and INR budget with Supabase authentication/sync and automatic `localStorage` fallback.
- **6-Stage OCR Label Extraction (`OpenCV` + `EasyOCR` + `RapidFuzz`):** Extracts only true cosmetic ingredients from curved/noisy bottle photos while filtering out directions, cautions, addresses, MRP, and batch codes, and repairing common OCR typos.
- **Multi-Source Unified Knowledge Base (`35,772+` Products):** Merges EU CosIng safety metadata (`cosing_inventory_v2.csv`, `skinsafe.db`, `matching_ingredients.json`), Sephora facial skincare (`clean_products.json`), Curated Indian/global INR staples (`curated_skincare_products.json`), and Open Beauty Facts India + Global dumps (`openbeautyfacts_all_products.csv`) with automatic photo cross-enrichment.
- **Allergy, Hidden Botanical & Harmful Substance Analysis:** Matches INCI names & synonyms, detects volatile perfume allergens hidden inside essential oils (e.g., `linalool` / `limonene` inside lavender/citrus oils while safely ignoring benign fatty alcohols like `cetyl alcohol`), and flags harmful substances in a clear **Conclusion** banner.
- **Explainable Recommendations & Similar Products:** Suggests safer, category-matched, budget-compliant swaps excluding user allergens, harmful toxins, and the scanned bottle itself (`>= 85%` similarity), plus non-water (`Aqua`) ingredient similarity matching.
- **Curated Safe Shop (`/shop/products`):** Browse 3-column photo cards filtered by category, skin profile, keyword, and max INR budget with direct store links.
- **My Routine — AM / PM Conflict Checker (`/routine/check`):** Build Morning (AM) and Evening (PM) shelves and detect unsafe active combinations (e.g., Retinoid + AHA/BHA, Retinoid + Benzoyl Peroxide, Benzoyl Peroxide + Vitamin C, Copper Peptides + Acids, Retinoids in AM, or missing AM SPF).
- **Side-by-Side Product Comparison (`/compare` & `/compare/ai`):** Compare any two products (including live web-fetched items) with 0–100 safety scores, flagged risks, shared actives, a deterministic winner, and an optional Gemini AI comparison verdict.
- **Google Gemini Interactions API Integration:**
  - Multi-turn **Ask SkinSafe AI** floating chatbot (`/chat`) using `previous_interaction_id` memory grounded in skin profile, current scan, and catalog matches.
  - **Auto Live Web Product Search (`/products/web-search`):** Automatically triggers `gemini-3.8-flash` + Google Search Grounding (`google_search` tool) with URL citations when local catalog search returns 0 hits.
  - **Async Routine Notes (`/recommendations/enhance`):** Adds personalized AI routine guidance after results render, with deterministic offline fallbacks when no API key is configured.

---

### Technology Stack
- **Frontend:** React 19, Vite 8, Tailwind CSS v4 (Botanical Glassmorphism UI + `React.lazy` code splitting), `lucide-react`
- **Auth & Persistence:** Supabase (`@supabase/supabase-js`) + Browser `localStorage` fallback
- **Backend:** Python 3.11, FastAPI, Uvicorn, Pydantic v2
- **Image Processing & OCR:** OpenCV (`opencv-python-headless`), EasyOCR, Pillow
- **Data Processing & Matching:** Pandas, NumPy, RapidFuzz, SQLite (`skinsafe.db`)
- **AI & Web Grounding:** Google Gemini Interactions API (`google-genai`: `gemini-3.5-flash-lite` & `gemini-3.8-flash` + `google_search` tool), `certifi` SSL verification
- **Testing & Version Control:** Pytest (42 automated backend unit & API tests), Git & GitHub

---

### Project Structure
```text
ICT_Capstone-Project_SkinSafe-AI/
├── abstract/
├── dataset/
│   ├── raw/
│   │   ├── ingredients/        # cosing_inventory_v2.csv
│   │   └── products/           # sephora_cosmetics.csv, curated_skincare_products.json
│   ├── processed/
│   └── final/                  # cosing_enrichment.csv, openbeautyfacts_all_products.csv, openfoodfacts_export.csv
├── documentation/
├── frontend/
│   ├── lib/                    # Supabase client setup
│   └── src/
│       ├── components/         # Dashboard, SkinProfile, AnalyzeProduct, AnalysisResults,
│       │                       # Shop, MyRoutine, ComparePage, ProductCompareModal, SkinChatbot
│       ├── utils/              # productNormalize.js, storeLinks.js, webSearch.js
│       ├── App.jsx             # Botanical glassmorphism layout & lazy routes
│       └── Auth.jsx            # Supabase authentication flow
├── backend/
│   ├── app/                    # OpenCV + EasyOCR 6-stage pipeline (/upload, /ocr, /ocr/{image_id})
│   ├── data/                   # matching_ingredients.json, clean_products.json, skinsafe.db
│   ├── database/               # CosIng & Open Beauty Facts ingestion/enrichment scripts
│   ├── services/               # ingredient_matcher, ingredient_analysis, allergen_components,
│   │                           # product_catalog, openbeautyfacts_products, category_predictor,
│   │                           # product_function_analyzer, recommendation_engine,
│   │                           # routine_checker, gemini_assistant
│   ├── tests/                  # 5 automated test suites (42 passing tests)
│   ├── main.py                 # Unified FastAPI server & startup index builder
│   └── requirements.txt
├── notebook/
├── README.md
└── .gitignore
```

---

### Running Locally

#### 1. Backend (FastAPI)
From the repository root:
```powershell
python -m venv venv
.\venv\Scripts\python.exe -m pip install -r backend\requirements.txt
# Optional: enable live Gemini chat, AI comparison verdicts, and Google Search product fallback
$env:GEMINI_API_KEY="your-gemini-api-key"
cd backend
..\venv\Scripts\python.exe -m uvicorn main:app --reload
```
The unified API runs at `http://127.0.0.1:8000` and exposes:
- **Core & Health:** `/`, `/health`
- **OCR Pipeline:** `/upload`, `/ocr`, `/ocr/{image_id}`
- **Catalog & Web Search:** `/products/search`, `/products/web-search`, `/shop/products`, `/predict-category`
- **Safety Analysis & Recommendations:** `/analyze`, `/recommendations/enhance`
- **Routine & Comparison:** `/routine/check`, `/compare`, `/compare/ai`
- **Gemini Assistant:** `/chat`, `/chat/status`

#### 2. Frontend (React + Vite)
Configure `frontend/.env` with `VITE_SUPABASE_URL` and `VITE_SUPABASE_ANON_KEY`, then run:
```bash
cd frontend
npm install
npm run dev
```

#### 3. Verification (Tests & Production Build)
```powershell
.\venv\Scripts\python.exe -m pytest backend\tests\test_gemini_assistant.py backend\tests\test_routine_and_compare.py backend\tests\test_ocr_pipeline.py backend\tests\test_recommendations_and_allergens.py backend\tests\test_openbeautyfacts_products.py -v
npm --prefix frontend run build
```

---

### Team Work Division

- **Member 1 — Joel (`Dataset & Database`):**
  Multi-source cosmetic data collection & cleaning (`Pandas`, `NumPy`), EU CosIng enrichment (`cosing_inventory_v2.csv`, `cosing_enrichment.csv`, `enrich_cosing.py`), Open Beauty Facts India & Global pipeline (`build_openbeautyfacts_all.py`, `openbeautyfacts_products.py` — `35,772+` products), Sephora + Curated INR dataset integration, image backfilling across deduplicated products, SQLite/JSON storage (`skinsafe.db`, `matching_ingredients.json`, `clean_products.json`), and inverted similarity indexing (`IngredientSimilarityIndex`).
- **Member 2 — Shahin (`Image Processing & OCR`):**
  Upload validation and 6-stage label OCR pipeline (`backend/app/main.py`, `backend/app/ocr.py`), OpenCV preprocessing (`resize_image`, grayscale, `fastNlMeansDenoising`, adaptive Gaussian thresholding), memory-cached EasyOCR reader, fuzzy ingredient header detection, packaging stop-word trimming (directions, cautions, addresses, MRP, batch codes), non-ingredient filtering (`clean_ingredients`), OCR typo repair + dictionary normalization, and `test_ocr_pipeline.py`.
- **Member 3 — Sumayya (`Ingredient Matching, Safety & Routine Analysis`):**
  3-tier `RapidFuzz` + INCI synonym matching (`ingredient_matcher.py`, `ingredient_analysis.py`), hidden botanical fragrance allergen rules vs. benign fatty alcohols (`allergen_components.py`), harmful substance flagging, CosIng benefit & category prediction (`product_function_analyzer.py`, `category_predictor.py`), AM/PM routine conflict detection & 2-product scoring (`routine_checker.py`), and `test_recommendations_and_allergens.py` / `test_routine_and_compare.py`.
- **Member 4 — Ananthika (`Frontend, Recommendation Engine, Shop & Gemini AI`):**
  Botanical glassmorphism React 19 + Tailwind CSS v4 + Vite 8 frontend (`App.jsx`, lazy routes, Supabase auth/sync + `localStorage` fallback), `Shop`, `MyRoutine`, `ComparePage`, `ProductCompareModal`, `SkinChatbot`, upgraded recommendation/shop filtering (`recommendation_engine.py`, `product_catalog.py`), Google Gemini Interactions API integration (`gemini_assistant.py` — multi-turn chat, live Google Search fallback, async routine tips, AI compare verdicts), and `test_gemini_assistant.py`.

---

### Disclaimer
SkinSafe AI is an informational tool. It does not provide medical advice, diagnose skin conditions, or guarantee that a cosmetic product is safe for every user.

---

### Project Status
Integrated end-to-end across multi-source datasets (`35,772+` products), 6-stage OpenCV/EasyOCR/RapidFuzz pipeline, personalized allergen & routine conflict engines, Google Gemini Interactions API + live Search Grounding, React glassmorphism frontend, and verified with `42 / 42` passing backend tests and a clean Vite production build.
