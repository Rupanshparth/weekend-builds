"""Per-call usage log and spend guard, using the shared CSV logger."""
import csv
import sys
import threading
from datetime import datetime, timezone

from . import config

sys.path.insert(0, str(config.ROOT.parent.parent))  # weekend-builds/ so `shared` imports
from shared.eval.usage import UsageLog, token_cost  # noqa: E402

_lock = threading.Lock()


def total_spend() -> float:
    if not config.USAGE_CSV.exists():
        return 0.0
    with open(config.USAGE_CSV) as f:
        return sum(float(r["cost_usd"] or 0) for r in csv.DictReader(f))


def check_budget() -> None:
    spent = total_spend()
    if spent >= config.BUDGET_USD:
        raise RuntimeError(f"budget reached: ${spent:.2f} of ${config.BUDGET_USD:.2f} (PI_BUDGET_USD)")


def log_call(row: dict) -> float:
    with _lock:
        log = UsageLog(str(config.USAGE_CSV), config.USAGE_FIELDS)
        cost = token_cost(row.get("input_tokens", 0), row.get("output_tokens", 0),
                          config.IN_PER_MTOK, config.OUT_PER_MTOK)
        log.append({"ts": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                    "model": config.MODEL, "cost_usd": round(cost, 6), **row})
        return cost
