import re
import cv2
import easyocr

_reader = None


def get_reader():
    """Load EasyOCR once. The first run downloads models, so internet is needed."""
    global _reader
    if _reader is None:
        _reader = easyocr.Reader(["en"], gpu=False)
    return _reader


def preprocess(image_path, use_threshold=False):
    img = cv2.imread(str(image_path))
    if img is None:
        raise ValueError("Could not read image")

    h, w = img.shape[:2]
    if w < 1000:  # upscale small images so text is readable
        scale = 1000 / w
        img = cv2.resize(img, None, fx=scale, fy=scale, interpolation=cv2.INTER_CUBIC)

    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    gray = cv2.fastNlMeansDenoising(gray, None, 10, 7, 21)

    if use_threshold:
        gray = cv2.adaptiveThreshold(
            gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY, 31, 10
        )
    return gray


def extract_text(image):
    lines = get_reader().readtext(image, detail=0, paragraph=True)
    return " ".join(lines)


STOP_WORDS = r"\b(best before|made in|manufactured|mfd|mfg|exp|warning|caution|directions|how to use|store|net wt)\b"


def clean_ingredients(text):
    t = text.replace("\n", " ")
    m = re.search(r"ingredients?\s*[:\-]?", t, re.I)
    if m:  # keep only the text after "Ingredients"
        t = t[m.end():]

    s = re.search(STOP_WORDS, t, re.I)
    if s:  # cut off everything after the list, e.g. "Best before"
        t = t[:s.start()]

    t = re.sub(r"\d+(\.\d+)?\s*%", "", t)  # remove percentages
    parts = re.split(r"[,;·•}\]|]|\.\s", t)  # commas, OCR look-alikes, sentence ends

    out, seen = [], set()
    for p in parts:
        p = re.sub(r"[^a-zA-Z0-9\-\/\s]", "", p).strip().lower()
        if len(p) >= 2 and p not in seen:
            seen.add(p)
            out.append(p)
    return out