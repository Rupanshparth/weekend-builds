"""PI Intake Screener CLI.

    python cli.py pi-03 --saved          # sample lead, saved extraction, no key
    python cli.py --text "Rear ended on Nov 18 2026, neck pain, saw a doctor."   # live (needs a key)
"""
import argparse
import json
from datetime import datetime
from pathlib import Path

from pi_intake.pipeline import screen

ROOT = Path(__file__).resolve().parent


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("lead", nargs="?")
    ap.add_argument("--saved", action="store_true")
    ap.add_argument("--text")
    ap.add_argument("--state", default="")
    a = ap.parse_args()
    if a.lead:
        c = next(json.loads(l) for l in open(ROOT / "eval/test_cases.jsonl") if json.loads(l)["id"] == a.lead)
        text, sub, state = c["input"]["text"], c["input"]["submitted_at"], c["input"]["form_state"]
    else:
        text, sub, state = a.text, datetime.now().isoformat(timespec="minutes"), a.state
    if a.saved:
        sheet, _ = screen(text, sub, state, saved=json.loads((ROOT / f"data/saved/{a.lead}.json").read_text()))
    else:
        from openai import OpenAI
        from pi_intake.extract import extract
        from pi_intake.usage import check_budget, log_call
        client = OpenAI()

        def ex(t, s):
            check_budget()
            return extract(client, t, s)
        sheet, meta = screen(text, sub, state, extractor=ex)
        log_call({"run_id": "cli", "lead": a.lead or "text", **meta["usage"], "latency_s": round(meta["latency_s"], 2)})
    print(f"{sheet['route_label'].upper()}\n  " + "\n  ".join(sheet["reasons"]))
    for k in ["case_type", "date_kind", "incident_date", "injured", "treatment", "represented", "minor", "language", "state"]:
        print(f"  {k:<14} {sheet[k]}")
    print("Not legal advice. Staff decide every route.")


if __name__ == "__main__":
    main()
