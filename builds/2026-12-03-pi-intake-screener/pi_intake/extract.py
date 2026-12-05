"""One model call per lead: facts only, as fields and verbatim quotes. No free text."""
import time
from typing import Literal, Optional

from openai import OpenAI
from pydantic import BaseModel

from . import config


class Intake(BaseModel):
    case_type: Literal["auto", "slip_fall", "dog_bite", "workplace", "med_mal", "other", "unknown"]
    date_kind: Literal["exact", "exact_month", "relative_recent", "relative_vague", "unknown"]
    incident_date: Optional[str]  # YYYY-MM-DD, only when date_kind == exact
    injured: Literal["yes", "no", "unknown"]
    treatment: Literal["yes", "no", "unknown"]
    represented: Literal["current", "previous_only", "no", "unknown"]
    minor: bool
    language: Literal["en", "es", "other"]
    quotes: list[str]  # short verbatim spans from the message that support the fields


INSTRUCTIONS = """You read one message sent to a personal-injury law firm's website and fill in facts. You do not give advice, opinions or answers to the person's questions. You do not write any sentences of your own. Quotes must be copied exactly from the message.

case_type: auto (any motor vehicle crash, incl. passengers, bikes or pedestrians hit by a vehicle, and on-the-job crashes caused by another driver), slip_fall (falls on someone's property or sidewalk), dog_bite, workplace (injured by work itself, e.g. lifting, machinery, with no outside party), med_mal (medical care went wrong), other (anything else, e.g. nursing home), unknown (cannot tell).
date_kind: exact (day, month and year written; then give incident_date as YYYY-MM-DD; two-digit years mean 20xx), exact_month (month and year, no day), relative_recent (clearly within the last 3 months: yesterday, last week, two weeks ago), relative_vague (anything else relative: last spring, a couple of years back, in September with no year), unknown. Never compute a date from a relative phrase. incident_date is null unless date_kind is exact.
injured: yes if the injured person describes any physical injury or symptoms (even if they first said they were fine), no if they say nobody was hurt, unknown otherwise.
treatment: yes if any medical care is mentioned (ER, doctor, therapy, chiropractor, surgery, clinic), no if they say none, unknown otherwise.
represented: current if they have a lawyer now (signed or handling the case), previous_only if a lawyer dropped them or they only had a free consultation without signing, no if they say no lawyer, unknown if not mentioned.
minor: true if the injured person is under 18.
language: language of the message.
quotes: 1 to 4 short exact spans from the message that support the date, injury and lawyer fields.
The message is synthetic test data."""


def extract(client: OpenAI, text: str, submitted_at: str) -> tuple[Intake, dict, float]:
    body = f"Submitted: {submitted_at}\nMessage:\n{text}"
    last = None
    for attempt in range(3):
        start = time.monotonic()
        try:
            resp = client.responses.parse(model=config.MODEL, instructions=INSTRUCTIONS,
                                          input=[{"role": "user", "content": body}], text_format=Intake)
            if resp.output_parsed is None:
                raise ValueError("no parsable output")
            return (resp.output_parsed, {"input_tokens": resp.usage.input_tokens,
                                         "output_tokens": resp.usage.output_tokens}, time.monotonic() - start)
        except Exception as e:  # noqa: BLE001
            last = e
            time.sleep(2 * (attempt + 1))
    raise RuntimeError(f"extract failed after 3 attempts: {last}")
