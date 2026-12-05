"""Photo -> transcription (model) -> decode + quote (code)."""
from .decode import BRANDS, decode, quote


def clean(f: dict):
    return f.get("value") if f.get("readable") == "clear" and f.get("value") else None


def read_plate(fields: dict) -> dict:
    """fields: Plate.model_dump(). Returns the full result."""
    brand = clean(fields["brand"])
    brand = next((b for b in BRANDS if brand and b.lower() == brand.strip().lower()), brand)
    model, serial, refrig = clean(fields["model_number"]), clean(fields["serial_number"]), clean(fields["refrigerant"])
    tons, year, notes = decode(brand, model, serial)
    tier, qnotes = quote(tons, refrig, year)
    return {"brand": brand, "model": model, "serial": serial, "refrigerant": refrig, "tons": tons,
            "year": year, "tier": tier, "notes": notes + qnotes, "raw": fields}


def read_real_plate(fields: dict) -> dict:
    """Real photos: size from the 6 supported model families; year only from a printed date."""
    import re
    from .decode import decode_real, quote
    model = clean(fields["model_number"])
    tons, fam = decode_real(model)
    md = clean(fields.get("manufacture_date") or {}) or ""
    y = re.search(r"(19|20)\d{2}", md)
    year = int(y.group(0)) if y else None
    tier, qnotes = quote(tons, clean(fields["refrigerant"]), year)
    notes = [] if tons else (["No model number readable: ask for a photo of the data plate."] if not model
                             else [f"Model {model} is not a supported family: look it up, no size guessed."])
    return {"brand": clean(fields["brand"]), "model": model, "family": fam, "tons": tons, "year": year,
            "refrigerant": clean(fields["refrigerant"]), "tier": tier, "notes": notes + qnotes, "raw": fields}
