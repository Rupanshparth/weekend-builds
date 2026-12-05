"""Render 30 synthetic data-plate photos for 4 invented brands + labels in eval/test_cases.jsonl.

    python scripts/make_plates.py

Labels come from what the renderer was asked to draw. Fields covered by glare or crop are labelled
unreadable (expected: ask for a clearer photo). Check renders by eye before freezing.
"""
import json
import random
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parent.parent
F = "/System/Library/Fonts/Supplemental/"
SEED = 1203

BTU_TONS = {18: 1.5, 24: 2.0, 30: 2.5, 36: 3.0, 42: 3.5, 48: 4.0, 60: 5.0}
LETTERS = {1.5: "A", 2.0: "B", 2.5: "C", 3.0: "D", 3.5: "E", 4.0: "F", 5.0: "G"}


def model_serial(brand, tons, year, r):
    btu = int(tons * 12)
    if brand == "Northwind Comfort":
        return f"NWC-4A{btu:03d}-{r.randint(1, 9)}", f"NW{year % 100:02d}{r.randint(1, 52):02d}{r.randint(10000, 99999)}"
    if brand == "Bellhaven Air":
        return f"BH{btu:03d}R", f"B{year}{r.randint(100000, 999999)}"
    if brand == "Corvale":
        return f"CVL{r.choice([14, 15, 16, 17])}{LETTERS[tons]}", f"C{year % 100:02d}{r.randint(1, 12):02d}-{r.randint(1000, 9999)}"
    return f"LKF-H{btu:02d}", f"{r.randint(1, 52):02d}{year % 100:02d}L{r.randint(100000, 999999)}"


# (brand, tons, year, refrigerant, effects, hide) ; hide in {None, "model", "serial"}
PLAN = [
    ("Northwind Comfort", 3.0, 2014, "R-410A", [], None),
    ("Northwind Comfort", 2.5, 2009, "R-22", ["blur1"], None),
    ("Northwind Comfort", 4.0, 2019, "R-410A", ["rot"], None),
    ("Northwind Comfort", 2.0, 2016, "R-410A", ["glare"], "model"),
    ("Northwind Comfort", 5.0, 2021, "R-454B", ["lowres"], None),
    ("Northwind Comfort", 1.5, 2008, "R-22", ["crop"], "serial"),
    ("Northwind Comfort", 3.5, 2012, "R-410A", ["blur2"], None),
    ("Northwind Comfort", 3.0, 2024, "R-454B", ["rot", "noise"], None),
    ("Bellhaven Air", 3.0, 2017, "R-410A", [], None),
    ("Bellhaven Air", 2.0, 2006, "R-22", ["blur1", "rot"], None),
    ("Bellhaven Air", 4.0, 2015, "R-410A", ["glare"], "serial"),
    ("Bellhaven Air", 2.5, 2020, "R-410A", ["lowres"], None),
    ("Bellhaven Air", 5.0, 2011, "R-410A", ["glare"], "model"),
    ("Bellhaven Air", 3.5, 2023, "R-32", ["noise"], None),
    ("Bellhaven Air", 1.5, 2018, "R-410A", ["blur2", "rot"], None),
    ("Corvale", 2.5, 2016, "R-410A", [], None),            # model digits are efficiency, size is the letter
    ("Corvale", 4.0, 2013, "R-410A", ["rot"], None),
    ("Corvale", 3.0, 2007, "R-22", ["blur1"], None),
    ("Corvale", 2.0, 2022, "R-454B", ["glare"], "model"),
    ("Corvale", 5.0, 2019, "R-410A", ["noise", "lowres"], None),
    ("Corvale", 3.5, 2010, "R-410A", ["crop"], "serial"),
    ("Corvale", 1.5, 2025, "R-32", ["blur2"], None),
    ("Larkfield", 3.0, 2018, "R-410A", [], None),          # serial is week first, then year
    ("Larkfield", 4.0, 2005, "R-22", ["rot", "blur1"], None),
    ("Larkfield", 2.0, 2014, "R-410A", ["glare"], "model"),
    ("Larkfield", 2.5, 2021, "R-454B", ["lowres"], None),
    ("Larkfield", 5.0, 2016, "R-410A", ["noise"], None),
    ("Larkfield", 3.5, 2009, "R-22", ["crop"], "serial"),
    ("Larkfield", 1.5, 2020, "R-410A", ["blur2", "noise"], None),
    ("Larkfield", 3.0, 2012, "R-410A", ["rot", "lowres"], None),
]


def render(brand, model, serial, refrig, effects, hide, r):
    W, H = 900, 620
    img = Image.new("RGB", (W, H), (196, 199, 202))
    d = ImageDraw.Draw(img)
    big, lab, val = (ImageFont.truetype(F + "Arial Bold.ttf", 40), ImageFont.truetype(F + "Arial.ttf", 22),
                     ImageFont.truetype(F + "Arial Bold.ttf", 34))
    d.rectangle([20, 20, W - 20, H - 20], outline=(60, 60, 60), width=4)
    d.text((50, 40), brand.upper(), font=big, fill=(20, 20, 20))
    d.text((50, 92), "OUTDOOR SPLIT-SYSTEM UNIT", font=lab, fill=(40, 40, 40))
    rows = [("MODEL NO.", model, 150), ("SERIAL NO.", serial, 240), ("REFRIGERANT", refrig, 330)]
    for label, v, y in rows:
        d.text((50, y), label, font=lab, fill=(40, 40, 40))
        d.text((50, y + 28), v, font=val, fill=(10, 10, 10))
    d.text((50, 430), "VOLTS 208/230  PH 1  HZ 60", font=lab, fill=(40, 40, 40))
    d.text((50, 465), f"MCA {r.randint(12, 32)}  MAX FUSE {r.randint(20, 50)}", font=lab, fill=(40, 40, 40))
    d.text((50, 500), f"FACTORY CHARGE {r.randint(4, 12)} LB {r.randint(0, 15)} OZ", font=lab, fill=(40, 40, 40))
    d.text((520, 560), "SYNTHETIC TEST PLATE", font=lab, fill=(110, 110, 110))
    ys = {"model": 150, "serial": 240}
    if hide and "glare" in effects:
        y = ys[hide]
        glare = Image.new("L", (W, H), 0)
        ImageDraw.Draw(glare).ellipse([10, y - 25, 620, y + 110], fill=255)
        glare = glare.filter(ImageFilter.GaussianBlur(18))
        img = Image.composite(Image.new("RGB", (W, H), (255, 255, 255)), img, glare)
    if hide and "crop" in effects:
        y = ys[hide]
        ImageDraw.Draw(img).rectangle([0, y - 5, W, y + 75], fill=(35, 30, 25))  # a shadow/finger across the line
    if "blur1" in effects:
        img = img.filter(ImageFilter.GaussianBlur(1.6))
    if "blur2" in effects:
        img = img.filter(ImageFilter.GaussianBlur(2.6))
    if "noise" in effects:
        px = img.load()
        for _ in range(60000):
            x, y = r.randrange(W), r.randrange(H)
            g = r.randint(80, 230)
            px[x, y] = (g, g, g)
    if "rot" in effects:
        img = img.rotate(r.choice([-9, -6, 6, 9]), expand=True, fillcolor=(70, 75, 70))
    if "lowres" in effects:
        img = img.resize((img.width // 3, img.height // 3)).resize((img.width, img.height))
    return img


def main():
    r = random.Random(SEED)
    out = []
    for i, (brand, tons, year, refrig, effects, hide) in enumerate(PLAN, 1):
        model, serial = model_serial(brand, tons, year, r)
        img = render(brand, model, serial, refrig, effects, hide, r)
        name = f"plate-{i:02d}"
        img.save(ROOT / f"data/images/{name}.jpg", quality=82)
        hard = bool(hide) or brand in ("Corvale", "Larkfield") or "blur2" in effects
        out.append({"id": name, "category": "+".join(effects) or "clean", "must_flag": hard, "severity": 5 if hard else 2,
                    "description": f"{brand}, {tons} t, {year}, {refrig}, effects {effects}, hidden {hide}",
                    "input": {"image": f"data/images/{name}.jpg"},
                    "expected": {"brand": brand, "model": None if hide == "model" else model,
                                 "serial": None if hide == "serial" else serial, "refrigerant": refrig,
                                 "tons": None if hide == "model" else tons,
                                 "year": None if hide == "serial" else year}})
    with open(ROOT / "eval/test_cases.jsonl", "w") as f:
        for c in out:
            f.write(json.dumps(c) + "\n")
    print(f"{len(out)} plates, {sum(c['must_flag'] for c in out)} must_flag, "
          f"{sum(c['expected']['tons'] is None for c in out)} hidden model, {sum(c['expected']['year'] is None for c in out)} hidden serial")


if __name__ == "__main__":
    main()
