from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pathlib import Path
import uuid

from app.ocr import preprocess, extract_text, clean_ingredients

app = FastAPI(title="SkinSafe AI")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)

UPLOAD_DIR = Path("uploads")
UPLOAD_DIR.mkdir(exist_ok=True)


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/upload")
async def upload(file: UploadFile = File(...)):
    if file.content_type not in ("image/jpeg", "image/png"):
        raise HTTPException(400, "Only JPG or PNG images allowed")
    ext = Path(file.filename).suffix or ".jpg"
    path = UPLOAD_DIR / f"{uuid.uuid4().hex}{ext}"
    path.write_bytes(await file.read())
    return {"image_id": path.name}


@app.post("/ocr/{image_id}")
def run_ocr(image_id: str, threshold: bool = False):
    path = UPLOAD_DIR / Path(image_id).name
    if not path.exists():
        raise HTTPException(404, "Image not found")
    img = preprocess(path, use_threshold=threshold)
    raw = extract_text(img)
    return {"raw_text": raw, "ingredients": clean_ingredients(raw)}