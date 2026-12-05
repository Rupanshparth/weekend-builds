"""Lead in -> intake sheet + route. The model extracts; code routes and guards."""
from .route import LABELS, route, safe_quotes


def screen(text: str, submitted_at: str, form_state: str = "", extractor=None, saved: dict | None = None):
    """Returns (sheet, meta). sheet has fields, route, route_label, reasons, quotes (verbatim only)."""
    meta = {"usage": {"input_tokens": 0, "output_tokens": 0}, "latency_s": 0.0}
    if saved is not None:
        fields = dict(saved)
    else:
        intake, meta["usage"], meta["latency_s"] = extractor(text, submitted_at)
        fields = intake.model_dump()
    quotes = fields.pop("quotes", []) or []
    kept = safe_quotes(quotes, text)
    meta["dropped_quotes"] = len(quotes) - len(kept)
    rt, reasons = route(fields, submitted_at)
    sheet = {**fields, "state": form_state or "not given", "route": rt, "route_label": LABELS[rt],
             "reasons": reasons, "quotes": kept}
    return sheet, meta
