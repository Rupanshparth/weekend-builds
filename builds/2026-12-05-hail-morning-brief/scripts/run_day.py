"""Read every comment of one SPC day with the model and save the reads (data/saved/day-YYMMDD.json).

    python scripts/run_day.py 250423
"""
import json
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from openai import OpenAI  # noqa: E402

from hail.config import ROOT  # noqa: E402
from hail.day import load_day  # noqa: E402
from hail.extract import extract  # noqa: E402
from hail.usage import check_budget, log_call  # noqa: E402

day = sys.argv[1]
client = OpenAI()
rows = load_day(day)


def one(r):
    if not r["comment"].strip("() ").isupper() and len(r["comment"]) > 6:
        check_budget()
        read, usage, lat = extract(client, r["comment"])
        log_call({"run_id": f"day-{day}", "lead": f"{day}-{r['row']}", **usage, "latency_s": round(lat, 2), "error": ""})
        return {"row": r["row"], **read.model_dump()}
    return {"row": r["row"], "source": "unknown", "damage": [], "mostly_smaller": False, "is_correction": False}


with ThreadPoolExecutor(5) as ex:
    reads = list(ex.map(one, rows))
(ROOT / f"data/saved/day-{day}.json").write_text(json.dumps(reads, indent=0))
print(day, len(rows), "reports,", sum(1 for r in rows if not r["comment"].strip("() ").isupper() and len(r["comment"]) > 6), "model calls")
