import uuid
from pathlib import Path

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware

from app.ocr import (
    clean_ingredients,
    decode_image_bytes,
    extract_text,
    normalize_with_dataset,
    preprocess,
    preprocess_bytes,
)

app = FastAPI(title="SkinSafe AI")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)

BASE_DIR = Path(__file__).resolve().parents[1]
UPLOAD_DIR = BASE_DIR / "uploads"
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

ALLOWED_CONTENT_TYPES = {"image/jpeg", "image/jpg", "image/png", "image/webp"}
ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}
MAX_FILE_SIZE_BYTES = 15 * 1024 * 1024  # 15 MB


async def _validate_and_read_image(file: UploadFile):
    """Validate uploaded image metadata, size, and decodable pixel data."""
    ext = Path(file.filename or "").suffix.lower()
    content_type = (file.content_type or "").lower()

    if content_type not in ALLOWED_CONTENT_TYPES and not (
        content_type in ("", "application/octet-stream") and ext in ALLOWED_EXTENSIONS
    ):
        raise HTTPException(400, "Only JPG, PNG, or WEBP images allowed")

    data = await file.read()
    if not data:
        raise HTTPException(400, "Uploaded file is empty")
    if len(data) > MAX_FILE_SIZE_BYTES:
        raise HTTPException(413, "Image exceeds 15 MB size limit")

    try:
        img = decode_image_bytes(data)
    except ValueError:
        raise HTTPException(400, "Invalid or corrupted image file")

    safe_ext = ext if ext in ALLOWED_EXTENSIONS else ".jpg"
    height, width = img.shape[:2]
    return data, safe_ext, width, height


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/upload")
async def upload(file: UploadFile = File(...)):
    data, ext, width, height = await _validate_and_read_image(file)
    path = UPLOAD_DIR / f"{uuid.uuid4().hex}{ext}"
    path.write_bytes(data)
    return {
        "image_id": path.name,
        "filename": file.filename,
        "content_type": file.content_type,
        "size_bytes": len(data),
        "width": width,
        "height": height,
    }


def _build_ocr_response(raw, cleaned, threshold, normalize, image_id=None):
    """Assemble the /ocr payload and prefer verified ingredients when available."""
    response = {
        "threshold": threshold,
        "raw_text": raw,
        "ingredients": cleaned,
    }
    if image_id is not None:
        response["image_id"] = image_id
    if normalize:
        normalized = normalize_with_dataset(cleaned)
        response["normalized_ingredients"] = normalized
        ing_only = [item["normalized"] for item in normalized if item.get("is_ingredient")]
        if ing_only:
            response["ingredients"] = ing_only
    return response


@app.post("/ocr/{image_id}")
def run_ocr(image_id: str, threshold: bool = False, normalize: bool = True):
    path = UPLOAD_DIR / Path(image_id).name
    if not path.exists():
        raise HTTPException(404, "Image not found")
    img = preprocess(path, use_threshold=threshold)
    raw = extract_text(img)
    cleaned = clean_ingredients(raw)
    return _build_ocr_response(raw, cleaned, threshold, normalize, image_id=path.name)


@app.post("/ocr")
async def upload_and_ocr(file: UploadFile = File(...), threshold: bool = False, normalize: bool = True):
    data, _, _, _ = await _validate_and_read_image(file)
    img = preprocess_bytes(data, use_threshold=threshold)
    raw = extract_text(img)
    cleaned = clean_ingredients(raw)
    return _build_ocr_response(raw, cleaned, threshold, normalize)
