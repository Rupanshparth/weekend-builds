"""Paths, model name, prices, audit settings. Overridable from .env."""
import os
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")

MODEL = os.getenv("PI_MODEL", "gpt-6.2-sol")
BUDGET_USD = float(os.getenv("PI_BUDGET_USD", "5"))

# USD per 1M tokens, copied from https://developers.openai.com/api/docs/pricing on 2026-12-03
# (standard tier, <=272K input tokens). Re-check before trusting the cost column.
PRICE_DATE = "2026-12-03"
PRICES = {
    "gpt-6.2-sol": (2.00, 10.00),
    "openai/gpt-6.2-sol": (2.00, 10.00),  # via OpenRouter, same list price (check bill)
    "gpt-6-sol": (2.00, 10.00),
    "gpt-6-luna": (0.10, 0.50),
}
IN_PER_MTOK, OUT_PER_MTOK = PRICES.get(MODEL, (2.00, 10.00))


USAGE_CSV = ROOT / "logs" / "usage.csv"
USAGE_FIELDS = ["ts", "run_id", "lead", "model", "input_tokens", "output_tokens",
                "cost_usd", "latency_s", "error"]

# Firm triage policy (synthetic firm). Not a legal deadline.
CASE_TYPES_TAKEN = {"auto", "slip_fall", "dog_bite"}
URGENT_AFTER_MONTHS = int(os.getenv("PI_URGENT_AFTER_MONTHS", "18"))
