"""PDF in -> deadline rows out. Model extracts; this module decides what is ready,
what needs a human, and (via rules.py) what the date is."""
from __future__ import annotations

import re
import time
from dataclasses import asdict, dataclass, field
from datetime import date, time as dtime

from . import config, extract as ex, rules
from .models import Clause, Extraction

EVENT_LABELS = {
    "earnest_money": "Earnest money deposit due", "inspection": "Inspection contingency",
    "financing": "Financing contingency", "appraisal": "Appraisal contingency",
    "title_review": "Title objections due", "disclosure_review": "Seller disclosure review",
    "closing": "Closing",
}
EVENT_ORDER = list(EVENT_LABELS)

FLAG_TEXT = {
    "NO_ACCEPTANCE_DATE": "The Date of Acceptance is blank, so nothing can be counted.",
    "ACCEPTANCE_UNREADABLE": "The Date of Acceptance could not be read with confidence.",
    "ACCEPTANCE_ALTERED": "The Date of Acceptance is struck out, overwritten or shows two dates.",
    "UNIT_UNSPECIFIED": "The clause says \"days\" without saying calendar or business.",
    "CONFLICT": "The main agreement and the addendum disagree on this deadline.",
    "NUMBER_MISMATCH": "The number in digits and the number in words disagree.",
    "HANDWRITTEN": "This clause has handwriting, a strike-through or initials on it.",
    "UNSUPPORTED_ANCHOR": "The clock starts from something other than acceptance or a written date.",
    "MISSING_NUMBER": "No number of days was found in this clause.",
    "DATE_UNREADABLE": "The written date could not be parsed.",
    "QUOTE_NOT_VERIFIED": "The quoted clause was not found in the PDF's text layer.",
    "IMPLAUSIBLE_NUMBER": "The number of days is outside 0-120.",
}

_ONES = {w: i for i, w in enumerate(
    "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen "
    "sixteen seventeen eighteen nineteen".split())}
_TENS = {"twenty": 20, "thirty": 30, "forty": 40, "fifty": 50, "sixty": 60, "seventy": 70,
         "eighty": 80, "ninety": 90}


def words_to_int(s: str) -> int | None:
    parts = re.split(r"[\s-]+", s.lower().strip().replace(" and ", " "))
    total = 0
    for p in parts:
        if p in _ONES:
            total += _ONES[p]
        elif p in _TENS:
            total += _TENS[p]
        elif p == "hundred":
            total = max(total, 1) * 100
        else:
            return None
    return total if parts and parts != [""] else None


def _norm(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", "", s.lower())


def parse_iso(s: str | None) -> date | None:
    try:
        return date.fromisoformat(s) if s else None
    except ValueError:
        return None


def parse_hhmm(s: str | None) -> dtime | None:
    try:
        return dtime.fromisoformat(s) if s else None
    except ValueError:
        return None


@dataclass
class Row:
    id: str
    event: str
    label: str
    status: str                       # "ready" | "needs_review"
    flags: list[dict] = field(default_factory=list)
    deadline_date: str | None = None  # ISO
    deadline_time: str | None = None  # HH:MM
    counting_rule: str = ""
    explanation: str = ""
    quote: str = ""
    alt_quotes: list[str] = field(default_factory=list)
    page: int | None = None
    number: int | None = None
    unit: str | None = None
    anchor: str | None = None
    verified_in_text_layer: bool | None = None


@dataclass
class Analysis:
    doc: str
    acceptance_date: str | None
    acceptance_status: str            # clear | blank | illegible | altered
    acceptance_quote: str | None
    acceptance_page: int | None
    rows: list[Row]
    usage: dict
    latency_s: float
    disclaimer: str = rules.DISCLAIMER

    def to_dict(self) -> dict:
        d = asdict(self)
        d["cost_usd"] = self.usage.get("cost_usd", 0.0)
        return d


def _signature(c: Clause) -> tuple:
    return (c.number_digits, c.unit, c.written_date, c.stated_time)


def _acceptance_state(e: Extraction) -> tuple[date | None, str]:
    if e.acceptance_altered:
        return None, "altered"
    if e.acceptance_status != "clear":
        return None, e.acceptance_status
    d = parse_iso(e.acceptance_date)
    return (d, "clear") if d else (None, "illegible")


def build_rows(e: Extraction, page_texts: list[str] | None = None) -> tuple[date | None, str, list[Row]]:
    """Pure function: no network. Turns a model Extraction into rows."""
    acc, acc_state = _acceptance_state(e)
    has_text_layer = bool(page_texts) and any(t.strip() for t in page_texts)

    groups: dict[str, list[Clause]] = {}
    for c in e.clauses:
        groups.setdefault(c.event, []).append(c)

    rows: list[Row] = []
    for event in sorted(groups, key=EVENT_ORDER.index):
        clauses = sorted(groups[event], key=lambda c: c.source != "body")
        primary = clauses[0]
        flags: list[str] = []

        if len({_signature(c) for c in clauses}) > 1:
            flags.append("CONFLICT")
        if any(c.handwritten_edit for c in clauses):
            flags.append("HANDWRITTEN")

        number = primary.number_digits
        if number is None and primary.number_words:
            number = words_to_int(primary.number_words)
        if primary.number_digits is not None and primary.number_words:
            wi = words_to_int(primary.number_words)
            if wi is None or wi != primary.number_digits:
                flags.append("NUMBER_MISMATCH")
        if primary.anchor == "acceptance" and number is None:
            flags.append("MISSING_NUMBER")
        if number is not None and not 0 <= number <= 120:
            flags.append("IMPLAUSIBLE_NUMBER")

        d_out: date | None = None
        t_out = parse_hhmm(primary.stated_time) or rules.DEFAULT_TIME
        explanation = rule_text = ""
        wd = None
        if primary.anchor == "other_event":
            flags.append("UNSUPPORTED_ANCHOR")
        elif primary.anchor == "written_date":
            wd = parse_iso(primary.written_date)
            if wd is None:
                flags.append("DATE_UNREADABLE")
        else:  # acceptance
            if primary.unit not in ("calendar", "business"):
                flags.append("UNIT_UNSPECIFIED")
            if acc is None:
                flags.append({"blank": "NO_ACCEPTANCE_DATE", "illegible": "ACCEPTANCE_UNREADABLE",
                              "altered": "ACCEPTANCE_ALTERED"}[acc_state])

        verified = None
        if has_text_layer:
            page_blob = _norm(" ".join(page_texts))
            verified = all(_norm(c.quote) in page_blob for c in clauses)
            if not verified:
                flags.append("QUOTE_NOT_VERIFIED")

        flags = list(dict.fromkeys(flags))
        if not flags:
            if primary.anchor == "written_date":
                d_out, rule_text = wd, "Date written in the clause, used as written."
                explanation = f"Clause gives {wd:%a %b} {wd.day}, {wd.year}. No counting, no rolling."
            else:
                comp = rules.compute(acc, number, primary.unit)
                d_out, explanation = comp.deadline, comp.explanation
                rule_text = f"{number} {primary.unit} days after acceptance ({acc:%a %b} {acc.day})"

        rows.append(Row(
            id=event, event=event, label=EVENT_LABELS[event],
            status="needs_review" if flags else "ready",
            flags=[{"code": f, "message": FLAG_TEXT[f]} for f in flags],
            deadline_date=d_out.isoformat() if d_out else None,
            deadline_time=t_out.strftime("%H:%M") if d_out else None,
            counting_rule=rule_text, explanation=explanation,
            quote=primary.quote, alt_quotes=[c.quote for c in clauses[1:]],
            page=primary.page, number=number, unit=primary.unit, anchor=primary.anchor,
            verified_in_text_layer=verified,
        ))
    return acc, acc_state, rows


def analyze(pdf_path: str, client=None, run_id: str = "adhoc", doc_name: str | None = None) -> Analysis:
    from openai import OpenAI

    from .usage import log_call, total_spend
    if total_spend() >= config.BUDGET_USD:
        raise RuntimeError(f"budget cap ${config.BUDGET_USD} reached (CC_BUDGET_USD)")
    client = client or OpenAI()
    doc_name = doc_name or pdf_path.rsplit("/", 1)[-1]
    start = time.monotonic()
    pngs, texts = ex.render_pages(pdf_path)
    try:
        extraction, usage, _lat = ex.extract(client, pngs)
    except Exception as err:
        log_call({"run_id": run_id, "doc": doc_name, "pages": len(pngs), "error": str(err)[:200],
                  "latency_s": round(time.monotonic() - start, 2)})
        raise
    latency = time.monotonic() - start
    cost = log_call({"run_id": run_id, "doc": doc_name, "pages": len(pngs), **usage,
                     "latency_s": round(latency, 2), "error": ""})
    acc, acc_state, rows = build_rows(extraction, texts)
    return Analysis(
        doc=doc_name, acceptance_date=acc.isoformat() if acc else None, acceptance_status=acc_state,
        acceptance_quote=extraction.acceptance_quote, acceptance_page=extraction.acceptance_page,
        rows=rows, usage={**usage, "cost_usd": cost}, latency_s=latency)
