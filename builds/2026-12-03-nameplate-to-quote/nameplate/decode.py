"""Decoding rules for 4 INVENTED brands, plus the invented company's quote tiers.
Real brands use their own (different) rules. Nothing here is a real manufacturer's format."""
import re

SIZE_LETTER = {"A": 1.5, "B": 2.0, "C": 2.5, "D": 3.0, "E": 3.5, "F": 4.0, "G": 5.0}
VALID_BTU = {18, 24, 30, 36, 42, 48, 60}

# brand: (model regex, how to get tons, serial regex, how to get year)
BRANDS = {
    "Northwind Comfort": (r"^NWC-4A(\d{3})-\d$", lambda m: _btu(m.group(1)),
                          r"^NW(\d{2})(\d{2})\d{5}$", lambda s: 2000 + int(s.group(1))),   # NW + YY WW
    "Bellhaven Air":     (r"^BH(\d{3})R$", lambda m: _btu(m.group(1)),
                          r"^B(\d{4})\d{6}$", lambda s: int(s.group(1))),               # B + YYYY
    "Corvale":           (r"^CVL(\d{2})([A-G])$", lambda m: SIZE_LETTER[m.group(2)],     # digits = efficiency, NOT size
                          r"^C(\d{2})(\d{2})-\d{4}$", lambda s: 2000 + int(s.group(1))),
    "Larkfield":         (r"^LKF-H(\d{2})$", lambda m: _btu(m.group(1)),
                          r"^(\d{2})(\d{2})L\d{6}$", lambda s: 2000 + int(s.group(2))),  # WW YY L: week FIRST
}


def _btu(digits: str):
    btu = int(digits)
    return btu / 12 if btu in VALID_BTU else None


def decode(brand: str, model: str | None, serial: str | None):
    """Returns (tons or None, year or None, notes). None means: ask for a clearer photo."""
    notes = []
    if brand not in BRANDS:
        return None, None, ["Brand not recognised: ask for a photo of the whole plate."]
    mre, mfn, sre, sfn = BRANDS[brand]
    tons = year = None
    m = re.match(mre, (model or "").strip().upper())
    if m:
        tons = mfn(m)
    if tons is None:
        notes.append("Model number unreadable or not a valid format for this brand: ask for a clearer photo.")
    s = re.match(sre, (serial or "").strip().upper())
    if s:
        year = sfn(s)
        if not 1990 <= year <= 2026 or (brand in ("Northwind Comfort", "Larkfield") and not 1 <= int(
                s.group(2 if brand == "Northwind Comfort" else 1)) <= 53):
            year = None
    if year is None:
        notes.append("Serial number unreadable or not valid: age unknown.")
    return tons, year, notes


TIERS = [(2.0, "A", "$6,800-8,400"), (3.0, "B", "$7,900-9,800"), (4.0, "C", "$9,200-11,600"),
         (5.0, "D", "$10,900-13,500")]  # invented company's illustrative price sheet


def quote(tons, refrigerant: str | None, year):
    if tons is None:
        return None, ["No quote: size unknown. Ask the homeowner for a clearer photo of the model number."]
    tier = next((t, p) for cap, t, p in TIERS if tons <= cap)
    notes = [f"Tier {tier[0]} ({tons:g} ton): {tier[1]} installed (illustrative price sheet)."]
    if (refrigerant or "").upper().replace(" ", "") == "R-22":
        notes.append("R-22 system: replacement, not recharge.")
    if year:
        notes.append(f"Built {year}, about {2026 - year} years old.")
    return tier[0], notes


# ---- Real model families seen in the public test photos (eval/real_sources.csv) -------------
# Size convention: nominal cooling BTU/h in thousands, as commonly documented for these lines
# (e.g. Goodman GSXN403610 and Trane 4TTR4036 = 036 = 3 ton; PickHVAC / HVACDirect guides).
# Only these 6 patterns are supported. Anything else -> "look up the model" (no guess).
REAL_FAMILIES = [
    ("Carrier 38 series",      r"^38[A-Z]{3}(\d{3})\d*"),
    ("ICP / KeepRite N4A3",    r"^N4A3(\d{2})[A-Z]"),
    ("Lennox XC",              r"^XC\d{2}-(\d{3})-"),
    ("Mitsubishi PUZ-A",       r"^PUZ-A(\d{2})[A-Z]"),
    ("Trane 4TTR",             r"^4TTR\d(\d{3})[A-Z]"),
    ("Unitary Products / York", r"^[A-Z]{4}-F(\d{3})[A-Z]"),
]


def decode_real(model: str | None):
    """Returns (tons or None, family or None)."""
    m = (model or "").strip().upper().replace(" ", "")
    for fam, rx in REAL_FAMILIES:
        hit = re.match(rx, m)
        if hit:
            return _btu(hit.group(1)), fam
    return None, None
