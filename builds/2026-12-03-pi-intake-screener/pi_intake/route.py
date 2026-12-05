"""Routing: the firm's triage policy in code. First matching rule wins. Not legal advice."""
from datetime import date, datetime

from . import config

LABELS = {"urgent_review": "Attorney review today (older incident)",
          "attorney_review": "Attorney review",
          "refer_out": "Suggest refer out (staff decides)",
          "needs_human": "Needs a person to call"}


def months_before(d: date, months: int) -> date:
    y, m = divmod(d.month - 1 - months, 12)
    year, month = d.year + y, m + 1
    for day in (d.day, 30, 29, 28):
        try:
            return date(year, month, day)
        except ValueError:
            continue


def route(f: dict, submitted_at: str) -> tuple[str, list[str]]:
    """f: extracted fields (dict). Returns (route, reasons). Reasons are fixed templates."""
    if f.get("minor"):
        return "needs_human", ["Injured person may be under 18: a person handles this intake."]
    if f.get("represented") == "current":
        return "refer_out", ["Says they have a lawyer now."]
    if f.get("case_type") not in config.CASE_TYPES_TAKEN | {"other", "unknown"}:
        return "refer_out", [f"Case type '{f.get('case_type')}' is not one this firm takes."]
    if f.get("injured") == "no":
        return "refer_out", ["No injury described."]
    unknown = []
    if f.get("case_type") in ("other", "unknown"):
        unknown.append("case type")
    if f.get("injured") == "unknown":
        unknown.append("injury")
    if f.get("date_kind") not in ("exact", "relative_recent"):
        unknown.append("incident date")
    if f.get("date_kind") == "exact" and not _parse(f.get("incident_date")):
        unknown.append("incident date (unreadable)")
    if unknown:
        return "needs_human", ["Not clear from the message: " + ", ".join(unknown) + "."]
    if f["date_kind"] == "exact":
        sub = datetime.fromisoformat(submitted_at).date()
        cutoff = months_before(sub, config.URGENT_AFTER_MONTHS)
        inc = _parse(f["incident_date"])
        if inc > sub:
            return "needs_human", ["Incident date is after the submission date."]
        if inc <= cutoff:
            extra = ["Lawyer not mentioned: ask whether they have one."] if f.get("represented") == "unknown" else []
            return "urgent_review", extra + [f"Incident {inc.isoformat()} is {config.URGENT_AFTER_MONTHS}+ months before submission "
                                     f"(firm triage threshold, not a filing deadline)."]
    reasons = ["Injured, case type taken, recent incident."]
    if f.get("represented") == "unknown":
        reasons.append("Lawyer not mentioned: ask whether they have one.")
    return "attorney_review", reasons


def _parse(s):
    try:
        return date.fromisoformat(s)
    except (TypeError, ValueError):
        return None


def safe_quotes(quotes: list[str], text: str) -> list[str]:
    """Advice guard: keep only quotes that appear verbatim in the lead's own message."""
    norm = " ".join(text.split())
    return [q for q in quotes if q and " ".join(q.split()) in norm]
