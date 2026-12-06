"""One model call per message: facts only, as fields and verbatim quotes. No free text."""
import time
from typing import Literal

from openai import OpenAI
from pydantic import BaseModel

from . import config

Conduct = Literal["repeated_calls", "contact_after_stop", "third_party_contact", "threat_legal_action",
                  "impersonation_or_scam", "no_validation_or_notice", "credit_reporting"]
Dispute = Literal["not_mine", "identity_theft", "paid_or_settled", "bankruptcy_discharged", "too_old", "wrong_amount"]


class Intake(BaseModel):
    about_debt_collection: Literal["yes", "no", "unknown"]
    conduct: list[Conduct]
    disputes: list[Dispute]
    sued: Literal["yes", "no", "unknown"]
    has_lawyer: Literal["yes", "no", "unknown"]
    minor: bool
    language: Literal["en", "es", "other"]
    quotes: list[str]


INSTRUCTIONS = """You read one message sent to a consumer-protection law firm's website and fill in facts. You do not give advice, opinions or answers to the person's questions. You do not write any sentences of your own. Quotes must be copied exactly from the message.

about_debt_collection: yes if someone is trying to collect a debt from the person (a collection agency, debt buyer, collection law firm, or a creditor chasing an unpaid or charged-off debt, including callers looking for someone else), or a collection account is on their credit report. no if the message is about something else (bank holds, fees, scams where the person sent money, mortgage escrow, etc.). unknown if you cannot tell.
conduct: every one the message describes: repeated_calls (many or constant calls), contact_after_stop (kept contacting after being told to stop or told it's the wrong person/number), third_party_contact (contacted employer, family or others about the debt), threat_legal_action (threatened to sue, garnish, arrest, take refunds, or said it goes to litigation), impersonation_or_scam (pretended to be an attorney, police, insurer or government, or the person believes the caller is a scam), no_validation_or_notice (never got notice of the debt, or asked for proof/validation and did not get it), credit_reporting (a collection or charged-off account is on, or being reported to, their credit report).
disputes: every reason the person gives for not owing it: not_mine (never had the account, wrong person), identity_theft, paid_or_settled, bankruptcy_discharged, too_old (statute of limitations or older than 7 years), wrong_amount.
sued: yes if they say they were served, have a court date or a lawsuit was filed against them; no if they say they have not been sued; unknown otherwise. A threat to sue is not sued.
has_lawyer: yes if they say they have a lawyer now, no if they say they don't, unknown if not mentioned.
minor: true if the person writing is under 18.
quotes: 1 to 4 short exact spans from the message supporting the conduct, disputes and sued fields. Text like XXXX is redaction; copy it as written."""


def extract(client: OpenAI, text: str) -> tuple[Intake, dict, float]:
    last = None
    for attempt in range(3):
        start = time.monotonic()
        try:
            resp = client.responses.parse(model=config.MODEL, instructions=INSTRUCTIONS,
                                          input=[{"role": "user", "content": f"Message:\n{text}"}], text_format=Intake)
            if resp.output_parsed is None:
                raise ValueError("no parsable output")
            return (resp.output_parsed, {"input_tokens": resp.usage.input_tokens,
                                         "output_tokens": resp.usage.output_tokens}, time.monotonic() - start)
        except Exception as e:  # noqa: BLE001
            last = e
            time.sleep(2 * (attempt + 1))
    raise RuntimeError(f"extract failed after 3 attempts: {last}")
