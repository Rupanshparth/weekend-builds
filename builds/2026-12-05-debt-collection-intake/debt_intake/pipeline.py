"""Message in -> fact sheet + route. The model extracts; code routes and guards."""
from .route import LABELS, no_advice, route, safe_quotes


def screen(text: str, extractor=None, saved: dict | None = None):
    meta = {"usage": {"input_tokens": 0, "output_tokens": 0}, "latency_s": 0.0}
    if saved is not None:
        fields = dict(saved)
    else:
        intake, meta["usage"], meta["latency_s"] = extractor(text)
        fields = intake.model_dump()
    quotes = fields.pop("quotes", []) or []
    kept = safe_quotes(quotes, text)
    meta["dropped_quotes"] = len(quotes) - len(kept)
    rt, reasons = route(fields)
    return no_advice({**fields, "route": rt, "route_label": LABELS[rt], "reasons": reasons, "quotes": kept}), meta
