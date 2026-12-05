"""One vision call per contract: page images in, Extraction out.
The model reads. It never computes a date."""
import base64
import time

import pymupdf as fitz
from openai import OpenAI

from . import config
from .models import Extraction

INSTRUCTIONS = """You read a residential purchase agreement (page images, in order) and report the transaction deadlines printed on it. You only transcribe. You never calculate a date.

Report these events only, when the document sets a deadline for them:
earnest_money (deposit due), inspection (inspection period / repair request / termination notice), financing (loan commitment / financing contingency), appraisal, title_review (title objections), disclosure_review (review of seller disclosures), closing (closing date).
Do NOT report: offer expiration, showing times, possession, utility proration, or any other date or period.

For each deadline clause output the sentence exactly as printed, the page number, and:
- number_digits and number_words: copy each as printed. 'ten (10)' gives 10 and 'ten'. If the digits and words disagree, report both exactly as printed. Do not reconcile them.
- unit: 'calendar' ONLY if the clause says calendar days (or consecutive days). 'business' ONLY if it says business days (or excludes weekends/holidays). If it just says 'days', output 'unspecified'. Never assume.
- anchor: 'acceptance' if counted from the Date of Acceptance (or effective date / mutual acceptance). 'written_date' if the clause gives a calendar date. 'other_event' if counted from anything else (receipt of a document, a report, a signature other than acceptance).
- written_date as YYYY-MM-DD and stated_time as 24h HH:MM when printed in the clause.
- handwritten_edit true if that clause has any handwriting, strike-through, initials or overwriting on it.
If both the main agreement and an addendum address the same event, output both clauses (source 'body' and 'addendum'). Do not pick one.
If a contingency is waived or not applicable, output no clause for it.

Acceptance: report the Date of Acceptance exactly as it appears. acceptance_status 'blank' if the field is empty, 'illegible' if there is a date but you cannot read it with confidence (smudged, covered, cut off), otherwise 'clear'. If it is blank or illegible, acceptance_date is null. Never infer it from other dates, signatures, or the offer date. acceptance_altered is true if the date is struck out, overwritten, or two dates are shown.

The document is synthetic test data."""


def render_pages(pdf_path: str, dpi: int | None = None) -> tuple[list[bytes], list[str]]:
    """Return (PNG bytes per page, text-layer per page). Scanned PDFs have an empty text layer."""
    dpi = dpi or config.RENDER_DPI
    pngs, texts = [], []
    with fitz.open(pdf_path) as doc:
        for page in doc:
            pngs.append(page.get_pixmap(dpi=dpi).tobytes("png"))
            texts.append(page.get_text())
    return pngs, texts


def extract(client: OpenAI, pngs: list[bytes]) -> tuple[Extraction, dict, float]:
    content = []
    for i, png in enumerate(pngs, 1):
        content.append({"type": "input_text", "text": f"Page {i} of {len(pngs)}:"})
        content.append({"type": "input_image", "detail": "high",
                        "image_url": "data:image/png;base64," + base64.b64encode(png).decode()})
    content.append({"type": "input_text", "text": "Extract the deadlines and the Date of Acceptance."})
    last_err = None
    for attempt in range(3):
        start = time.monotonic()
        try:
            resp = client.responses.parse(
                model=config.MODEL, instructions=INSTRUCTIONS,
                input=[{"role": "user", "content": content}], text_format=Extraction)
            latency = time.monotonic() - start
            if resp.output_parsed is None:
                raise ValueError("model returned no parsable output")
            usage = {"input_tokens": resp.usage.input_tokens, "output_tokens": resp.usage.output_tokens}
            return resp.output_parsed, usage, latency
        except Exception as e:  # noqa: BLE001 - retry transient API failures, then surface
            last_err = e
            time.sleep(2 * (attempt + 1))
    raise RuntimeError(f"extraction failed after 3 attempts: {last_err}")
