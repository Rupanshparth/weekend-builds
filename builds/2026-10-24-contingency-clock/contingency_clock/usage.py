"""Per-call usage log (tokens, cost, latency) using the shared CSV logger."""
import sys
import threading
from datetime import datetime, timezone

from . import config

sys.path.insert(0, str(config.ROOT.parent.parent))  # weekend-builds/ so `shared` imports
from shared.eval.usage import UsageLog, token_cost  # noqa: E402

_lock = threading.Lock()
_log = None


def log_call(row: dict) -> float:
    """Append one row; returns cost_usd."""
    global _log
    with _lock:
        if _log is None:
            _log = UsageLog(str(config.USAGE_CSV), config.USAGE_FIELDS)
        cost = token_cost(row.get("input_tokens", 0), row.get("output_tokens", 0),
                          config.IN_PER_MTOK, config.OUT_PER_MTOK)
        _log.append({"ts": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                     "model": config.MODEL, "cost_usd": round(cost, 6), **row})
        return cost


def total_spend() -> float:
    import csv
    if not config.USAGE_CSV.exists():
        return 0.0
    with open(config.USAGE_CSV) as f:
        return sum(float(r["cost_usd"] or 0) for r in csv.DictReader(f))
