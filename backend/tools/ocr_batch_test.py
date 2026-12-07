import csv
import re
import sys
import time
from pathlib import Path

from rapidfuzz import fuzz

BACKEND = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND))
from app.ocr import clean_ingredients, extract_text, get_reader, preprocess

IMG_DIR = BACKEND / "test_images"
GROUND_TRUTH_FILE = IMG_DIR / "ground_truth.txt"
OUT = IMG_DIR / "results.csv"
EXTS = {".jpg", ".jpeg", ".png", ".webp"}


def load_ground_truth_map():
    """Load label -> ingredient list mapping from ground_truth.txt."""
    mapping = {}
    if not GROUND_TRUTH_FILE.exists():
        return mapping
    for line in GROUND_TRUTH_FILE.read_text(encoding="utf-8").splitlines():
        if ":" not in line:
            continue
        key, vals = line.split(":", 1)
        items = [t.strip().lower() for t in vals.split(",") if t.strip()]
        mapping[key.strip().lower()] = items
    return mapping


def load_truth(img, gt_map):
    """Find ground-truth ingredients via per-image .txt or ground_truth.txt."""
    f = img.with_suffix(".txt")
    if f.exists():
        return [t.strip().lower() for t in f.read_text(encoding="utf-8").split(",") if t.strip()]
    stem = img.stem.lower()
    m = re.match(r"^(label\d+)", stem)
    if m and m.group(1) in gt_map:
        return gt_map[m.group(1)]
    return gt_map.get(stem, [])


def matches(a, b, thr=80):
    return fuzz.WRatio(a, b) >= thr


def main():
    images = sorted(p for p in IMG_DIR.iterdir() if p.suffix.lower() in EXTS)
    if not images:
        print(f"No images found in {IMG_DIR}")
        return

    gt_map = load_ground_truth_map()
    get_reader()  # load the model first so loading time isn't counted

    rows = []
    for img in images:
        truth = load_truth(img, gt_map)
        for use_thr in (False, True):
            start = time.time()
            raw = extract_text(preprocess(img, use_threshold=use_thr))
            secs = round(time.time() - start, 1)
            pred = clean_ingredients(raw)

            recall = precision = ""
            if truth:
                found = sum(1 for t in truth if any(matches(t, p) for p in pred))
                good = sum(1 for p in pred if any(matches(p, t) for t in truth))
                recall = round(found / len(truth), 2)
                precision = round(good / len(pred), 2) if pred else 0

            rows.append([img.name, use_thr, secs, len(pred), len(truth) or "", recall, precision, "; ".join(pred)])
            print(f"{img.name:20} threshold={use_thr!s:5} {secs:>5}s  extracted={len(pred):>2}/{len(truth):<2}  recall={recall!s:>4}  precision={precision!s:>4}")

    with open(OUT, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["image", "threshold", "seconds", "extracted", "true_count", "recall", "precision", "ingredients"])
        w.writerows(rows)
    print(f"\nSaved to {OUT}")


if __name__ == "__main__":
    main()
