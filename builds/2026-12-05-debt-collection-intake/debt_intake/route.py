"""Routing: the firm's intake policy in code. First matching rule wins. Not legal advice."""

LABELS = {"attorney_today": "Attorney today (says they were sued)",
          "attorney_review": "Attorney review",
          "needs_human": "Needs a person to call",
          "not_our_area": "Not our area (staff confirms)"}

ADVICE_MARKERS = ("you should", "you can sue", "you have a case", "you will win", "you don't owe", "i recommend")


def route(f: dict) -> tuple[str, list[str]]:
    if f.get("minor"):
        return "needs_human", ["Writer may be under 18: a person handles this intake."]
    if f.get("has_lawyer") == "yes":
        return "needs_human", ["Says they have a lawyer: ask whether that lawyer handles this."]
    if f.get("sued") == "yes":
        return "attorney_today", ["Says they were sued or have a court date."]
    conduct, disputes = f.get("conduct") or [], f.get("disputes") or []
    if f.get("about_debt_collection") == "yes" and (conduct or disputes):
        return "attorney_review", ["Collector conduct: " + (", ".join(conduct) or "none named"),
                                   "Says they don't owe it: " + (", ".join(disputes) or "not stated")]
    if f.get("about_debt_collection") == "no" and not conduct and not disputes:
        return "not_our_area", ["Not about a debt collector, no collector conduct described."]
    return "needs_human", ["Not clear from the message what happened."]


def safe_quotes(quotes: list[str], text: str) -> list[str]:
    """Advice guard: keep only quotes that appear verbatim in the person's own message."""
    norm = " ".join(text.split())
    return [q for q in quotes if q and " ".join(q.split()) in norm]


def no_advice(sheet: dict) -> dict:
    """Code-level refusal: nothing on the sheet may be generated advice. Reasons are fixed templates,
    quotes are verbatim; any reason containing advice language is replaced."""
    sheet["reasons"] = [r if not any(m in r.lower() for m in ADVICE_MARKERS) else "[removed]" for r in sheet["reasons"]]
    return sheet
