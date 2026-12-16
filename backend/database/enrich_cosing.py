import csv
import json
import re
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
ROOT_DIR = BASE_DIR.parent
COSING_PATH = ROOT_DIR / "dataset" / "raw" / "ingredients" / "cosing_inventory_v2.csv"
MATCHING_PATH = BASE_DIR / "data" / "matching_ingredients.json"


def _norm_name(value):
    return re.sub(r"\s+", " ", str(value or "").strip().lower())


def _norm_cas_tokens(cas_value):
    tokens = []
    for part in re.split(r"[/,;]", str(cas_value or "")):
        cleaned = part.strip()
        if cleaned and cleaned not in {"-", "na", "n/a"}:
            tokens.append(cleaned)
    return tokens


def _format_function(fn_text):
    cleaned = re.sub(r"\s+", " ", str(fn_text or "").strip())
    if not cleaned or cleaned.upper() == "NOT REPORTED":
        return ""
    # Preserve standard acronyms while converting CosIng ALL-CAPS to sentence/title style.
    words = []
    for word in cleaned.split(" "):
        if word.upper() in {"UV", "SPF", "PH", "AHA", "BHA"}:
            words.append(word.upper())
        elif words:
            words.append(word.lower())
        else:
            words.append(word.capitalize())
    return " ".join(words)


def build_cosing_lookup(cosing_path=COSING_PATH):
    by_name = {}
    by_cas = {}

    with open(cosing_path, "r", encoding="utf-8-sig", errors="ignore") as file:
        reader = csv.DictReader(file)
        for row in reader:
            inci = _norm_name(row.get("INCI name"))
            raw_functions = [
                _format_function(fn)
                for fn in str(row.get("Function") or "").split(",")
            ]
            functions = [fn for fn in raw_functions if fn]
            restriction = str(row.get("Restriction") or "").strip()
            description = re.sub(
                r"\s+", " ", str(row.get("Chem/IUPAC Name / Description") or "").strip()
            )

            entry = {
                "functions": functions,
                "restriction": restriction,
                "description": description,
            }

            if inci:
                existing = by_name.get(inci)
                if existing is None:
                    by_name[inci] = entry
                else:
                    for fn in functions:
                        if fn not in existing["functions"]:
                            existing["functions"].append(fn)
                    if restriction and not existing["restriction"]:
                        existing["restriction"] = restriction
                    if description and not existing["description"]:
                        existing["description"] = description

            for cas in _norm_cas_tokens(row.get("CAS No")):
                if cas not in by_cas and functions:
                    by_cas[cas] = entry

    return by_name, by_cas


def enrich_matching_ingredients(
    cosing_path=COSING_PATH, matching_path=MATCHING_PATH
):
    by_name, by_cas = build_cosing_lookup(cosing_path)

    with open(matching_path, "r", encoding="utf-8") as file:
        ingredients = json.load(file)

    matched_count = 0
    newly_populated_functions = 0

    for item in ingredients:
        candidates = [_norm_name(item.get("name"))]
        candidates.extend(_norm_name(alias) for alias in item.get("aliases", []))

        cosing_entry = None
        for candidate in candidates:
            if candidate and candidate in by_name:
                cosing_entry = by_name[candidate]
                break

        if cosing_entry is None:
            for cas in _norm_cas_tokens(item.get("casNo")):
                if cas in by_cas:
                    cosing_entry = by_cas[cas]
                    break

        if cosing_entry is None:
            continue

        matched_count += 1
        existing_functions = list(item.get("functions") or [])
        seen_lower = {fn.strip().lower() for fn in existing_functions if fn}
        had_functions = bool(seen_lower)

        for fn in cosing_entry["functions"]:
            if fn.lower() not in seen_lower:
                existing_functions.append(fn)
                seen_lower.add(fn.lower())

        if existing_functions and not had_functions:
            newly_populated_functions += 1

        item["functions"] = existing_functions
        item["cosing_functions"] = cosing_entry["functions"]
        if cosing_entry["restriction"]:
            item["cosing_restriction"] = cosing_entry["restriction"]
        if cosing_entry["description"] and not item.get("description"):
            item["description"] = cosing_entry["description"][:280]

    with open(matching_path, "w", encoding="utf-8") as file:
        json.dump(ingredients, file, indent=2, ensure_ascii=False)

    print(f"Total ingredients: {len(ingredients)}")
    print(f"Matched in CosIng: {matched_count}")
    print(f"Newly populated functions (previously empty): {newly_populated_functions}")
    print(f"Total with functions now: {sum(1 for x in ingredients if x.get('functions'))}")


if __name__ == "__main__":
    enrich_matching_ingredients()
