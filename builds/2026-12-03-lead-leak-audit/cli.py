"""Lead Leak Audit from the command line.

    python cli.py log-06 --saved                      # sample log, saved labels, no key
    python cli.py path/to/export.csv --close-rate 0.5 --ticket 450
"""
import argparse
import json
from pathlib import Path

from lead_leak.pipeline import audit_log, load_hours, saved_path, summary
from lead_leak.report import lost_rows, text_report

ROOT = Path(__file__).resolve().parent


def main():
    ap = argparse.ArgumentParser(description="Find paid job requests that were missed and never called back.")
    ap.add_argument("log", help="sample name (log-01..log-25) or a CSV path")
    ap.add_argument("--saved", action="store_true", help="use saved labels (sample logs only, no API key)")
    ap.add_argument("--close-rate", type=float)
    ap.add_argument("--ticket", type=float)
    a = ap.parse_args()
    path = ROOT / "data/logs" / f"{a.log}.csv" if not a.log.endswith(".csv") else Path(a.log)
    text = path.read_text()
    if a.saved:
        audit, meta = audit_log(text, load_hours(), saved_labels=json.loads(saved_path(a.log).read_text()))
    else:
        from openai import OpenAI
        from lead_leak.classify import classify
        from lead_leak.usage import check_budget, log_call
        client = OpenAI()

        def labeler(notes):
            check_budget()
            return classify(client, notes)
        audit, meta = audit_log(text, load_hours(), labeler=labeler)
        log_call({"run_id": "cli", "log": path.name, **meta["usage"], "latency_s": round(meta["latency_s"], 2)})
    print(text_report(summary(audit), lost_rows(audit, meta["reasons"]), a.close_rate, a.ticket))


if __name__ == "__main__":
    main()
