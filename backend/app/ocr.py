import re
import sqlite3
from pathlib import Path

import cv2
import easyocr
import numpy as np
from rapidfuzz import fuzz, process

_reader = None
_vocab_cache = None

REPO_ROOT = Path(__file__).resolve().parents[2]
SKINSAFE_DB_PATH = REPO_ROOT / "dataset" / "final" / "skinsafe.db"


def get_reader():
    """Load EasyOCR once. The first run downloads models, so internet is needed."""
    global _reader
    if _reader is None:
        _reader = easyocr.Reader(["en"], gpu=False)
    return _reader


def resize_image(img, min_width=1000, max_dim=2200):
    """Upscale small images for readability and downscale oversized photos for speed."""
    h, w = img.shape[:2]
    if w < min_width:
        scale = min_width / w
        return cv2.resize(img, None, fx=scale, fy=scale, interpolation=cv2.INTER_CUBIC)
    if max(h, w) > max_dim and min(h, w) > 800:
        scale = max_dim / max(h, w)
        return cv2.resize(img, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA)
    return img


def to_grayscale(img):
    """Convert a BGR/BGRA image to single-channel grayscale."""
    if len(img.shape) == 2:
        return img
    if img.shape[2] == 4:
        return cv2.cvtColor(img, cv2.COLOR_BGRA2GRAY)
    return cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)


def denoise_image(gray):
    """Apply gentle non-local means denoising to reduce grain without smearing small text."""
    return cv2.fastNlMeansDenoising(gray, None, h=6, templateWindowSize=7, searchWindowSize=21)


def threshold_image(gray, method="adaptive"):
    """Binarize a grayscale image using adaptive Gaussian or Otsu thresholding."""
    if method == "otsu":
        _, binary = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
        return binary
    return cv2.adaptiveThreshold(
        gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY, 31, 10
    )


def decode_image_bytes(image_bytes):
    """Decode raw image bytes into an OpenCV BGR array."""
    arr = np.frombuffer(image_bytes, dtype=np.uint8)
    img = cv2.imdecode(arr, cv2.IMREAD_COLOR)
    if img is None:
        raise ValueError("Could not decode image")
    return img


def preprocess_array(img, use_threshold=False, threshold_method="adaptive"):
    """Run the OpenCV preprocessing pipeline: resize, grayscale, denoise, and optional threshold."""
    img = resize_image(img)
    gray = to_grayscale(img)
    gray = denoise_image(gray)
    if use_threshold:
        gray = threshold_image(gray, method=threshold_method)
    return gray


def preprocess(image_path, use_threshold=False, threshold_method="adaptive"):
    """Load an image from disk and apply OpenCV preprocessing."""
    img = cv2.imread(str(image_path))
    if img is None:
        raise ValueError("Could not read image")
    return preprocess_array(img, use_threshold=use_threshold, threshold_method=threshold_method)


def preprocess_bytes(image_bytes, use_threshold=False, threshold_method="adaptive"):
    """Decode an in-memory image and apply OpenCV preprocessing."""
    img = decode_image_bytes(image_bytes)
    return preprocess_array(img, use_threshold=use_threshold, threshold_method=threshold_method)


def extract_text(image, paragraph=True):
    """Extract text from a preprocessed image using EasyOCR."""
    lines = get_reader().readtext(image, detail=0, paragraph=paragraph)
    return " ".join(lines)


HEADER_STRICT = re.compile(
    r"(?:^|[\s\d\-:/])([i1l]?ngr[eéë]d[il1][eao]nts?)\s*[:\-]",
    re.I,
)
HEADER_LOOSE = re.compile(
    r"(?:^|\s)([i1l]?ngr[eéë]d[il1][eao]nts?)\b",
    re.I,
)

STOP_WORDS = re.compile(
    r"\b("
    r"best before|made\s*in|manufactured|distributed by|all rights reserved|"
    r"mfd|mfg|exp|warnings?|cautions?|directions?|how to use|store in|net wt|"
    r"f\.?\s*i\.?\s*l\.?|recicla|recycle|buiten het bereik|keep out of reach|"
    r"depositar|www\."
    r")\b",
    re.I,
)

NOISE_TOKEN = re.compile(r"^(\d+|\d+\s*ml|e?\d+ml|\d+g)$", re.I)


def _extract_ingredient_section(text):
    """Locate the ingredient list block, avoiding marketing mentions like 'derived-ingredients'."""
    strict_matches = list(HEADER_STRICT.finditer(text))
    if strict_matches:
        return text[strict_matches[-1].end():]

    loose_match = HEADER_LOOSE.search(text)
    if loose_match:
        return text[loose_match.end():]

    return text


def clean_ingredients(text):
    """Clean raw OCR text into a deduplicated list of normalized ingredient strings."""
    t = re.sub(r"\s+", " ", text.replace("\n", " ")).strip()
    t = _extract_ingredient_section(t)

    stop_match = STOP_WORDS.search(t)
    if stop_match:
        t = t[:stop_match.start()]

    # Remove percentage expressions such as 5-15%, <5%, 0.5%
    t = re.sub(r"[<>]?\s*\d+(?:\s*-\s*\d+|\.\d+)?\s*%", " ", t)
    # Remove formula codes like (F.I.L. Z70014407/1)
    t = re.sub(r"\(\s*f\.?\s*i\.?\s*l\.?[^)]*\)", " ", t, flags=re.I)

    # Split on commas, semicolons, bullets, pipes, and sentence-ending periods
    parts = re.split(r"[,;·•}\]|*+]|\.\s+", t)

    out, seen = [], set()
    for part in parts:
        cleaned = re.sub(r"[^a-zA-Z0-9\-\/\s]", " ", part)
        cleaned = re.sub(r"\s+", " ", cleaned).strip(" -/").lower()
        if len(cleaned) < 2 or NOISE_TOKEN.match(cleaned):
            continue
        if cleaned not in seen:
            seen.add(cleaned)
            out.append(cleaned)
    return out


def _load_dataset_vocabulary():
    """Load standardized ingredient names and synonyms from Member 1's skinsafe.db."""
    global _vocab_cache
    if _vocab_cache is not None:
        return _vocab_cache

    if not SKINSAFE_DB_PATH.exists():
        _vocab_cache = ({}, [])
        return _vocab_cache

    conn = sqlite3.connect(str(SKINSAFE_DB_PATH))
    try:
        id_to_name = {}
        term_to_canonical = {}

        for ing_id, name in conn.execute("SELECT ingredient_id, ingredient_name FROM ingredients"):
            if not name:
                continue
            canonical = " ".join(name.lower().strip().split())
            id_to_name[ing_id] = canonical
            norm = canonical.replace("-", " ")
            term_to_canonical.setdefault(norm, canonical)

        for syn, ing_id in conn.execute("SELECT synonym, ingredient_id FROM synonyms"):
            if not syn or ing_id not in id_to_name:
                continue
            norm_syn = " ".join(syn.lower().strip().replace("-", " ").split())
            if norm_syn:
                term_to_canonical.setdefault(norm_syn, id_to_name[ing_id])

        _vocab_cache = (term_to_canonical, list(term_to_canonical.keys()))
        return _vocab_cache
    finally:
        conn.close()


def normalize_with_dataset(tokens, score_cutoff=88):
    """Snap OCR-cleaned ingredient tokens to Member 1's standardized dataset names when confident."""
    term_to_canonical, keys = _load_dataset_vocabulary()
    if not keys:
        return [{"ocr": t, "normalized": t, "confidence": None} for t in tokens]

    results = []
    for token in tokens:
        candidates = [" ".join(token.lower().strip().replace("-", " ").split())]
        if "/" in token:
            candidates.extend(
                " ".join(p.lower().strip().replace("-", " ").split())
                for p in token.split("/")
                if p.strip()
            )

        matched_canonical = None
        best_score = 0.0
        for cand in candidates:
            if cand in term_to_canonical:
                matched_canonical = term_to_canonical[cand]
                best_score = 100.0
                break

        if matched_canonical is None:
            for cand in candidates:
                if len(cand) < 4:
                    continue
                res = process.extractOne(cand, keys, scorer=fuzz.WRatio, score_cutoff=score_cutoff)
                if res and res[1] > best_score:
                    matched_canonical = term_to_canonical[res[0]]
                    best_score = float(res[1])

        results.append({
            "ocr": token,
            "normalized": matched_canonical if matched_canonical else token,
            "confidence": round(best_score, 1) if matched_canonical else 0.0,
        })
    return results
