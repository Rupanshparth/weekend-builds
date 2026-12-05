"""Paths, model name, prices. Everything overridable from .env."""
import os
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")

MODEL = os.getenv("CC_MODEL", "gpt-6-sol")
BUDGET_USD = float(os.getenv("CC_BUDGET_USD", "15"))
RENDER_DPI = int(os.getenv("CC_RENDER_DPI", "150"))

# USD per 1M tokens, copied from https://developers.openai.com/api/docs/pricing on 2026-10-24
# (standard tier, <=272K input tokens). Re-check before trusting the cost column.
PRICE_DATE = "2026-10-24"
PRICES = {
    "gpt-6-sol": (2.00, 10.00),
    "gpt-6.1-sol": (2.00, 10.00),
    "gpt-6-luna": (0.10, 0.50),
}
IN_PER_MTOK, OUT_PER_MTOK = PRICES.get(MODEL, (2.00, 10.00))

USAGE_CSV = ROOT / "logs" / "usage.csv"
USAGE_FIELDS = ["ts", "run_id", "doc", "model", "pages", "input_tokens", "output_tokens",
                "cost_usd", "latency_s", "error"]
