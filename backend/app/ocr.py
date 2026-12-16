import json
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
MATCHING_INGREDIENTS_PATH = REPO_ROOT / "backend" / "data" / "matching_ingredients.json"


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
    r"(?:^|[\s\d\-:/\[])(?:[kt]ey\s+|active\s+|full\s+|other\s+)?([i1l]?n[cg]r[eéëf][do0][i1l]?[eé]?[nh][t1i]s?|ingredients?|composition)\s*[:\-;]",
    re.I,
)
HEADER_LOOSE = re.compile(
    r"(?:^|\s)(?:[kt]ey\s+|active\s+|full\s+|other\s+)?([i1l]?n[cg]r[eéëf][do0][i1l]?[eé]?[nh][t1i]s|ingredients)\b",
    re.I,
)

STOP_WORDS = re.compile(
    r"(?:"
    r"for\s*external\s*use(?:\s*only)?|"
    r"ereterial\s*use(?:\s*only)?|"
    r"e[xr]?ter[ni]al\s*use(?:\s*only)?|"
    r"external\s*use\s*only|"
    r"\buse\s+only\s*[;,.]|"
    r"st[o0]re\s*in\s*a?\s*co[o0]l|"
    r"cool\s*[_\s]*(?:&|and)?\s*dr[yk](?:[_\s]*(?:place|flee|fliae))?|"
    r"\bma[dqg]e\s*(?:in\s*)?india\b|"
    r"madeinindia|"
    r"\b[ae]d+o?ress\s*of(?:\s*the)?|"
    r"\b(?:best\s*before|use\s*before|made\s*in|manufactured(?:\s*by)?|marketed\s*by|"
    r"distributed\s*by|all\s*rights\s*reserved|customer\s*care|toll\s*free|helpline|"
    r"batch\s*no|dry\s*place|mfd|mfg|exp|pkd|mrp|incl\s*of\s*all\s*taxes|"
    r"warnings?|cautions?|directions?|how\s*to\s*use|patch\s*test|"
    r"store\s*in|net\s*(?:wt|vol)|vevolume|keep\s*out\s*of\s*reach|"
    r"avoid\s*(?:direct\s*)?contact\s*with\s*eyes|discontinue\s*use|"
    r"poewash|face\s*wash|rsh\s*global|"
    r"f\.?\s*i\.?\s*l\.?|recicla|recycle|buiten\s*het\s*bereik|depositar)\b|"
    r"www\.|@"
    r")",
    re.I,
)

NON_INGREDIENT_TOKEN_RE = re.compile(
    r"(?:"
    r"for\s*external|external\s*use|store\s*in|cool\s*(?:&|and)?\s*dry|dry\s*place|"
    r"made\s*in|ma[dqg]e\s*india|india|manufactured|marketed|distributed|"
    r"address|adoress|customer\s*care|toll\s*free|helpline|email|e[\-\s]?mail|"
    r"batch\s*no|mfg|mfd|exp|pkd|mrp|incl|taxes|net\s*(?:wt|vol)|lic\s*no|"
    r"best\s*before|use\s*before|keep\s*out|reach\s*of\s*children|"
    r"warnings?|cautions?|directions?|how\s*to\s*use|patch\s*test|"
    r"apply\s*(?:to|on|gently|evenly|daily)|wet\s*face|massage\s*gently|rinse|"
    r"pat\s*dry|seconds?|minutes?|twice\s*daily|avoid\s*(?:direct\s*)?contact|"
    r"with\s*eyes|discontinue|paraben\s*free|sulph?ate\s*free|silicone\s*free|"
    r"cruelty\s*free|dermatologically|clinically|tested|proven|"
    r"pvt\s*ltd|private\s*limited|\bllp\b|\bltd\b|\binc\b|\bgmbh\b|"
    r"\bface\s*wash\b|\bface\s*mask\b|\bcleanser\b|\bmoisturizer\b|"
    r"www\.|http"
    r")",
    re.I,
)

GENERIC_STOP_SINGLETONS = {
    "ml", "gm", "kg", "mg", "ph", "rs", "inr", "mrp", "no", "dt",
    "in", "of", "the", "by", "for", "and", "or", "to", "on", "at", "with",
    "use", "only", "face", "skin", "body", "hair", "apply", "rinse", "dry",
    "cool", "store", "warning", "caution", "directions", "ingredients",
}

COSMETIC_SUFFIX_RE = re.compile(
    r"\b(?:extract|oil|butter|wax|juice|water|aqua|acid|glycol|glycerin|glycerine|"
    r"alcohol|ester|ether|oxide|hydroxide|chloride|sulfate|sulphate|phosphate|"
    r"citrate|lactate|stearate|palmitate|benzoate|sorbate|paraben|peptide|"
    r"ceramide|retinol|vitamin|niacinamide|panthenol|tocopherol|allantoin|"
    r"squalane|urea|silica|kaolin|bentonite|mica|talc|clay|filtrate|ferment|"
    r"powder|gum|resin|leaf|root|seed|flower|bark|peel|fruit|stem|"
    r"glucoside|betaine|taurate|sarcosinate|glutamate|siloxane|dimethicone|"
    r"methicone|copolymer|crosspolymer|carbomer|hyaluronate|ascorbate)\b",
    re.I,
)

NOISE_TOKEN = re.compile(r"^(\d+|\d+\s*ml|e?\d+ml|\d+g)$", re.I)

_OCR_WORD_FIXES = {
    "alog": "aloe",
    "aloevara": "aloe vera",
    "creen": "green",
    "grecn": "green",
    "qreen": "green",
    "salicylk": "salicylic",
    "salicylc": "salicylic",
    "salicyllc": "salicylic",
    "salicyltc": "salicylic",
    "acia": "acid",
    "acld": "acid",
    "hylauronic": "hyaluronic",
    "hyaluroinc": "hyaluronic",
    "niacinimide": "niacinamide",
    "glycerlne": "glycerin",
    "phenoxyethonal": "phenoxyethanol",
    "aertract": "extract",
    "ertract": "extract",
    "extarct": "extract",
    "extrct": "extract",
    "exract": "extract",
    "julce": "juice",
    "juiee": "juice",
    "woter": "water",
    "vitanin": "vitamin",
}
_OCR_WORD_RE = re.compile(
    r"\b(" + "|".join(re.escape(k) for k in _OCR_WORD_FIXES) + r")\b",
    re.I,
)


def repair_ocr_typos(token):
    """Fix high-certainty single-word OCR misreads without altering valid ingredient words."""
    if not token:
        return token
    repaired = _OCR_WORD_RE.sub(lambda m: _OCR_WORD_FIXES[m.group(1).lower()], token)
    # Strip trailing clipped 'extract' artifact glued after 'salicylic acid' (e.g. 'Salicylk Acia {aertract')
    repaired = re.sub(r"\b(salicylic\s+acid)\s+extract\b", r"\1", repaired, flags=re.I)
    return repaired


def _extract_ingredient_section(text):
    """Locate the ingredient list block, avoiding marketing mentions like 'derived-ingredients'."""
    strict_matches = list(HEADER_STRICT.finditer(text))
    if strict_matches:
        return text[strict_matches[-1].end():], True

    # Fuzzy header WITH trailing delimiter (e.g. "INCREDIENTS;", "INGRED1ENTS:")
    fuzzy_strict_end = None
    for match in re.finditer(r"(?<!-)\b([a-zA-Z0-9]{8,15})\s*[:\-;]", text):
        word = match.group(1).lower()
        if fuzz.ratio(word, "ingredients") >= 78:
            fuzzy_strict_end = match.end()
    if fuzzy_strict_end is not None:
        return text[fuzzy_strict_end:], True

    loose_matches = [
        m for m in HEADER_LOOSE.finditer(text)
        if not re.match(r"^\s*(?:visit|may|are|that|used|label|list)\b", text[m.end():], re.I)
    ]
    if loose_matches:
        return text[loose_matches[-1].end():], True

    # Fuzzy fallback for mangled plural header words without punctuation
    for match in re.finditer(r"(?<!-)\b([a-zA-Z0-9]{8,15})\b", text):
        word = match.group(1).lower()
        if fuzz.ratio(word, "ingredients") >= 78 and not re.match(
            r"^\s*(?:visit|may|are|that|used|label|list)\b",
            text[match.end():],
            re.I,
        ):
            return text[match.end():], True

    return text, False


_MANY_DIGITS_RE = re.compile(r"\d{3,}")
_DIGIT_RE = re.compile(r"\d")
_ALPHA_RE = re.compile(r"[a-z]")


def _is_non_ingredient_fragment(cleaned):
    """Return True when a split OCR chunk looks like packaging prose, codes, or noise."""
    if (
        len(cleaned) < 2
        or len(cleaned) > 80
        or len(cleaned.split()) > 8
        or cleaned in GENERIC_STOP_SINGLETONS
        or NOISE_TOKEN.match(cleaned)
        or STOP_WORDS.search(cleaned)
        or NON_INGREDIENT_TOKEN_RE.search(cleaned)
    ):
        return True

    # Reject dates, batch codes, pin codes, phone numbers, prices
    if _MANY_DIGITS_RE.search(cleaned):
        return True
    digits = len(_DIGIT_RE.findall(cleaned))
    letters = len(_ALPHA_RE.findall(cleaned))
    if digits > 0 and digits >= letters:
        return True

    return False


def clean_ingredients(text):
    """Clean raw OCR text into a deduplicated list of normalized ingredient strings."""
    t = re.sub(r"\s+", " ", text.replace("\n", " ")).strip()
    t, found_header = _extract_ingredient_section(t)

    if found_header:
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
        # If no explicit header was found, trim any inline STOP_WORDS tail inside a part
        if not found_header:
            part_stop = STOP_WORDS.search(part)
            if part_stop:
                part = part[:part_stop.start()]
        cleaned = re.sub(r"[^a-zA-Z0-9\-\/\s]", " ", part)
        cleaned = re.sub(r"\s+", " ", cleaned).strip(" -/").lower()
        if _is_non_ingredient_fragment(cleaned):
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

        # Also include clean ingredient names from matching_ingredients.json for wider INCI coverage
        if MATCHING_INGREDIENTS_PATH.exists():
            try:
                with open(MATCHING_INGREDIENTS_PATH, "r", encoding="utf-8") as mf:
                    ing_records = json.load(mf)
                for rec in ing_records:
                    raw_name = str(rec.get("name") or "").strip()
                    if not raw_name or '"' in raw_name:
                        continue
                    norm_rec = " ".join(raw_name.lower().replace("-", " ").split())
                    if (
                        len(norm_rec) < 2
                        or len(norm_rec) > 65
                        or len(norm_rec.split()) > 6
                        or NON_INGREDIENT_TOKEN_RE.search(norm_rec)
                    ):
                        continue
                    term_to_canonical.setdefault(norm_rec, " ".join(raw_name.lower().split()))
                    for alias in rec.get("aliases") or []:
                        raw_alias = str(alias or "").strip()
                        if not raw_alias or '"' in raw_alias:
                            continue
                        norm_alias = " ".join(raw_alias.lower().replace("-", " ").split())
                        if (
                            2 <= len(norm_alias) <= 65
                            and len(norm_alias.split()) <= 6
                            and not NON_INGREDIENT_TOKEN_RE.search(norm_alias)
                        ):
                            term_to_canonical.setdefault(norm_alias, " ".join(raw_name.lower().split()))
            except Exception:
                pass

        # Ensure common plain-English label names stay recognizable even if DB uses INCI Latin names
        for common_name in (
            "aloe vera juice",
            "aloe vera leaf juice",
            "green tea extract",
            "green tea leaf extract",
            "cica extract",
            "centella asiatica extract",
            "salicylic acid",
            "hyaluronic acid",
            "niacinamide",
        ):
            term_to_canonical.setdefault(common_name, common_name)

        _vocab_cache = (term_to_canonical, list(term_to_canonical.keys()))
        return _vocab_cache
    finally:
        conn.close()


def normalize_with_dataset(tokens, score_cutoff=88):
    """Snap OCR-cleaned ingredient tokens to standardized dataset names when confident."""
    term_to_canonical, keys = _load_dataset_vocabulary()

    results = []
    for token in tokens:
        repaired_token = repair_ocr_typos(token)
        if not keys:
            is_ing = bool(
                not _is_non_ingredient_fragment(repaired_token)
                and (COSMETIC_SUFFIX_RE.search(repaired_token) or len(repaired_token.split()) <= 4)
            )
            results.append({
                "ocr": token,
                "normalized": repaired_token,
                "confidence": None,
                "is_ingredient": is_ing,
            })
            continue

        candidates = [" ".join(repaired_token.lower().strip().replace("-", " ").split())]
        if "/" in repaired_token:
            candidates.extend(
                " ".join(p.lower().strip().replace("-", " ").split())
                for p in repaired_token.split("/")
                if p.strip()
            )

        matched_canonical = None
        best_score = 0.0
        for cand in candidates:
            if cand in term_to_canonical:
                matched_canonical = term_to_canonical[cand]
                best_score = 100.0
                break

        near_match = False
        if matched_canonical is None:
            for cand in candidates:
                if len(cand) < 4 or len(cand) > 80 or len(cand.split()) > 8:
                    continue
                res = process.extractOne(
                    cand,
                    keys,
                    scorer=fuzz.token_sort_ratio,
                    score_cutoff=78,
                )
                if res:
                    if res[1] >= score_cutoff and res[1] > best_score:
                        matched_canonical = term_to_canonical[res[0]]
                        best_score = float(res[1])
                    elif res[1] >= 78:
                        near_match = True

        is_ing = bool(
            matched_canonical is not None
            or near_match
            or (
                not _is_non_ingredient_fragment(repaired_token)
                and len(repaired_token.split()) <= 5
                and COSMETIC_SUFFIX_RE.search(repaired_token)
            )
        )

        results.append({
            "ocr": token,
            "normalized": matched_canonical if matched_canonical else repaired_token,
            "confidence": round(best_score, 1) if matched_canonical else 0.0,
            "is_ingredient": is_ing,
        })
    return results
