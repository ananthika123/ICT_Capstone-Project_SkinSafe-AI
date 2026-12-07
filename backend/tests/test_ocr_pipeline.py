import sys
from pathlib import Path

import cv2
import numpy as np
from fastapi.testclient import TestClient

BACKEND = Path(__file__).resolve().parents[1]
if str(BACKEND) not in sys.path:
    sys.path.insert(0, str(BACKEND))

from app.main import UPLOAD_DIR, app  # noqa: E402
from app.ocr import (  # noqa: E402
    SKINSAFE_DB_PATH,
    clean_ingredients,
    denoise_image,
    normalize_with_dataset,
    preprocess_array,
    preprocess_bytes,
    resize_image,
    threshold_image,
    to_grayscale,
)

client = TestClient(app)


def _make_png_bytes(width=400, height=200):
    img = np.full((height, width, 3), 255, dtype=np.uint8)
    cv2.putText(
        img,
        "INGREDIENTS: Aqua, Glycerin",
        (10, 100),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.7,
        (0, 0, 0),
        2,
    )
    ok, buf = cv2.imencode(".png", img)
    assert ok
    return buf.tobytes()


def test_health():
    res = client.get("/health")
    assert res.status_code == 200
    assert res.json() == {"status": "ok"}


def test_upload_valid_png_and_cleanup():
    png_bytes = _make_png_bytes(320, 180)
    res = client.post("/upload", files={"file": ("label.png", png_bytes, "image/png")})
    assert res.status_code == 200
    body = res.json()
    assert body["filename"] == "label.png"
    assert body["width"] == 320
    assert body["height"] == 180
    assert body["size_bytes"] == len(png_bytes)

    saved = UPLOAD_DIR / body["image_id"]
    assert saved.exists()
    saved.unlink()


def test_upload_rejects_invalid_type():
    res = client.post("/upload", files={"file": ("notes.txt", b"hello", "text/plain")})
    assert res.status_code == 400


def test_upload_rejects_empty_file():
    res = client.post("/upload", files={"file": ("empty.jpg", b"", "image/jpeg")})
    assert res.status_code == 400


def test_upload_rejects_corrupt_image():
    res = client.post("/upload", files={"file": ("bad.jpg", b"not-an-image", "image/jpeg")})
    assert res.status_code == 400


def test_ocr_missing_image_returns_404():
    res = client.post("/ocr/does_not_exist.jpg")
    assert res.status_code == 404


def test_opencv_preprocessing_stages():
    small = np.zeros((300, 400, 3), dtype=np.uint8)
    upscaled = resize_image(small)
    assert upscaled.shape[1] == 1000

    large = np.zeros((3000, 4000, 3), dtype=np.uint8)
    downscaled = resize_image(large)
    assert max(downscaled.shape[:2]) == 2200

    gray = to_grayscale(upscaled)
    assert gray.ndim == 2

    denoised = denoise_image(gray)
    assert denoised.shape == gray.shape

    binary_adaptive = threshold_image(denoised, method="adaptive")
    assert set(np.unique(binary_adaptive)).issubset({0, 255})

    binary_otsu = threshold_image(denoised, method="otsu")
    assert set(np.unique(binary_otsu)).issubset({0, 255})

    out = preprocess_array(small, use_threshold=True)
    assert out.ndim == 2
    assert out.shape[1] == 1000

    out_bytes = preprocess_bytes(_make_png_bytes(400, 200), use_threshold=False)
    assert out_bytes.ndim == 2


def test_clean_ingredients_handles_real_world_noise():
    raw = (
        "No animal derived-ingredients or by-products. HOW TO USE: Apply daily. "
        "967618 03 - INGREDIENTS: Aqua / Water, Glycerin, 2.5% Niacinamide; "
        "Tocopherol • Phenoxyethanol, Glycerin (F.I.L. Z70014407/1). "
        "Made in France. Best before 12M."
    )
    cleaned = clean_ingredients(raw)
    assert cleaned == [
        "aqua / water",
        "glycerin",
        "niacinamide",
        "tocopherol",
        "phenoxyethanol",
    ]


def test_ocr_endpoint_with_mocked_reader(monkeypatch):
    monkeypatch.setattr(
        "app.main.extract_text",
        lambda img: "INGREDIENTS: Aqua, Glycerin, Niacinamide. Warnings: Keep out of reach.",
    )
    png_bytes = _make_png_bytes()
    res = client.post("/ocr?threshold=true", files={"file": ("label.png", png_bytes, "image/png")})
    assert res.status_code == 200
    body = res.json()
    assert body["threshold"] is True
    assert body["ingredients"] == ["aqua", "glycerin", "niacinamide"]
    assert len(body["normalized_ingredients"]) == 3
    assert body["normalized_ingredients"][1]["confidence"] == 100.0


def test_normalize_with_member1_dataset():
    assert SKINSAFE_DB_PATH.exists()
    res = normalize_with_dataset([
        "aqua / water",
        "niacinimide",
        "sodium c14-16 olefin sullonate",
        "unknownxyz999",
    ])
    assert res[0]["confidence"] == 100.0
    assert "niacinamide" in res[1]["normalized"]
    assert res[1]["confidence"] >= 88.0
    assert "sulfonate" in res[2]["normalized"]
    assert res[2]["confidence"] >= 88.0
    assert res[3]["confidence"] == 0.0


def test_clean_and_normalize_real_product_from_member1_db():
    import sqlite3

    conn = sqlite3.connect(str(SKINSAFE_DB_PATH))
    try:
        row = conn.execute(
            "SELECT ingredients_text FROM products WHERE ingredients_text IS NOT NULL LIMIT 1"
        ).fetchone()
    finally:
        conn.close()

    assert row is not None
    cleaned = clean_ingredients(f"INGREDIENTS: {row[0]}")
    assert len(cleaned) >= 5
    normalized = normalize_with_dataset(cleaned)
    matched = [item for item in normalized if item["confidence"] >= 88.0]
    assert len(matched) >= len(cleaned) // 2
