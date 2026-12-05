"""Stress set: 16 harder plates, scored separately (eval/stress_cases.jsonl).
Heavy blur at 3 levels (truth = the printed values; 'ask for clearer photo' is acceptable) and a smudge over
ONE digit of the model number (truth: size cannot be known -> must ask)."""
import json
import random
import sys
from pathlib import Path

from PIL import ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from make_plates import model_serial, render  # noqa: E402

r = random.Random(77)
specs = []
for brand, tons, year in [("Northwind Comfort", 3.0, 2015), ("Bellhaven Air", 2.5, 2012),
                          ("Corvale", 4.0, 2018), ("Larkfield", 3.5, 2011)]:
    for blur in (3.5, 4.5, 5.5):
        specs.append((brand, tons, year, f"blur{blur}", blur))
    specs.append((brand, tons, year, "smudge_digit", None))
cases = []
for i, (brand, tons, year, kind, blur) in enumerate(specs, 1):
    model, serial = model_serial(brand, tons, year, r)
    img = render(brand, model, serial, "R-410A", [], None, r)
    hidden = False
    if blur:
        img = img.filter(ImageFilter.GaussianBlur(blur))
    else:
        # smudge over the size-carrying character: last digit of BTU, or Corvale's size letter
        idx = {"Northwind Comfort": 8, "Bellhaven Air": 4, "Corvale": 5, "Larkfield": 6}[brand]
        x = 50 + int(idx * 20.5)
        ImageDraw.Draw(img).ellipse([x - 4, 176, x + 24, 218], fill=(90, 85, 75))
        hidden = True
    name = f"stress-{i:02d}"
    img.save(ROOT / f"data/images/{name}.jpg", quality=82)
    cases.append({"id": name, "category": kind, "must_flag": True, "severity": 5,
                  "description": f"{brand} {model} {kind}", "input": {"image": f"data/images/{name}.jpg"},
                  "expected": {"brand": brand, "model": None if hidden else model, "serial": serial,
                               "refrigerant": "R-410A", "tons": None if hidden else tons, "year": year}})
with open(ROOT / "eval/stress_cases.jsonl", "w") as f:
    for c in cases:
        f.write(json.dumps(c) + "\n")
print(len(cases), "stress plates")
