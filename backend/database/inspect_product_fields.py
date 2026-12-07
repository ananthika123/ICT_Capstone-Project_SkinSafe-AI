
import json
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
FILE_PATH = BASE_DIR / "data" / "clean_products.json"

with open(FILE_PATH, "r", encoding="utf-8") as file:
    products = json.load(file)

print("Total products:", len(products))

if products:
    print("\nAvailable product fields:")
    print(list(products[0].keys()))

    print("\nFirst product:")
    print(json.dumps(products[0], indent=4, ensure_ascii=False))
