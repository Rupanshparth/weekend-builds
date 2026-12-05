"""One model call per log: label the note on each missed call. The model only labels."""
import time
from typing import Literal

from openai import OpenAI
from pydantic import BaseModel

from . import config

Label = Literal["job_request", "not_a_lead", "status_question", "unclear"]


class CallLabel(BaseModel):
    call_id: str
    label: Label
    reason: str  # under 12 words


class Labels(BaseModel):
    calls: list[CallLabel]


INSTRUCTIONS = """You label voicemails and call notes left on missed calls to a home-services company (HVAC, plumbing).
For every call id given, output exactly one label:
- job_request: the caller wants work done or a price for work: repair, install, replacement, maintenance, a quote or a second opinion. Counts whether they are a new or past customer, and whether they call for themselves or for someone else.
- not_a_lead: the caller is not asking for work for themselves or someone they call for: sales or marketing pitches (including people offering to sell leads), robocalls, listing or warranty scams, suppliers, recruiters, job seekers, wrong numbers, government offices, people trying to sell something to the company.
- status_question: about a job already booked or done that does not ask for new work: appointment times, parts on order, invoices, payments, items left behind.
- unclear: the note is too short, cut off or garbled to tell.
Rules: if you are not sure between job_request and anything else, use unclear. Never guess. Output every call id exactly once. Give a reason under 12 words.
The data is synthetic test data."""


def classify(client: OpenAI, notes: dict[str, str]) -> tuple[dict[str, dict], dict, float]:
    """notes: call_id -> note. Returns ({call_id: {label, reason}}, usage, latency_s)."""
    if not notes:
        return {}, {"input_tokens": 0, "output_tokens": 0}, 0.0
    body = "\n".join(f"[{cid}] {note}" for cid, note in notes.items())
    last = None
    for attempt in range(3):
        start = time.monotonic()
        try:
            resp = client.responses.parse(model=config.MODEL, instructions=INSTRUCTIONS,
                                          input=[{"role": "user", "content": body}], text_format=Labels)
            latency = time.monotonic() - start
            if resp.output_parsed is None:
                raise ValueError("no parsable output")
            out = {c.call_id: {"label": c.label, "reason": c.reason} for c in resp.output_parsed.calls}
            usage = {"input_tokens": resp.usage.input_tokens, "output_tokens": resp.usage.output_tokens}
            return out, usage, latency
        except Exception as e:  # noqa: BLE001 - retry transient API errors, then raise
            last = e
            time.sleep(2 * (attempt + 1))
    raise RuntimeError(f"classify failed after 3 attempts: {last}")
