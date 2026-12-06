"""Paths, model name, prices. Overridable from .env."""
import os
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")

MODEL = os.getenv("HB_MODEL", "gpt-6.2-sol")
BUDGET_USD = float(os.getenv("HB_BUDGET_USD", "5"))

# USD per 1M tokens, https://developers.openai.com/api/docs/pricing checked 2026-12-03.
PRICE_DATE = "2026-12-03"
PRICES = {"gpt-6.2-sol": (2.00, 10.00), "openai/gpt-6.2-sol": (2.00, 10.00)}
IN_PER_MTOK, OUT_PER_MTOK = PRICES.get(MODEL, (2.00, 10.00))

USAGE_CSV = ROOT / "logs" / "usage.csv"
USAGE_FIELDS = ["ts", "run_id", "lead", "model", "input_tokens", "output_tokens", "cost_usd", "latency_s", "error"]
