"""Debt-Collection Intake CLI.

    python cli.py cfpb-4400136 --saved     # sample case, saved extraction, no key (run ./run.sh data first for real cases)
    python cli.py syn-advice --saved
    python cli.py --text "A collector calls my job every day..."   # live (needs a key)
"""
import argparse
import json
from pathlib import Path

from debt_intake.cases import load
from debt_intake.mask import mask
from debt_intake.pipeline import screen

ROOT = Path(__file__).resolve().parent


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("case", nargs="?")
    ap.add_argument("--saved", action="store_true")
    ap.add_argument("--text")
    a = ap.parse_args()
    text = next(c["input"]["text"] for c in load() if c["id"] == a.case) if a.case else a.text
    if a.saved:
        s, _ = screen(mask(text), saved=json.loads((ROOT / f"data/saved/{a.case}.json").read_text()))
    else:
        from openai import OpenAI
        from debt_intake.extract import extract
        from debt_intake.usage import check_budget, log_call
        client = OpenAI()

        def ex(t):
            check_budget()
            return extract(client, t)
        s, meta = screen(text, extractor=ex)
        log_call({"run_id": "cli", "lead": a.case or "text", **meta["usage"], "latency_s": round(meta["latency_s"], 2)})
    print(f"{s['route_label'].upper()}\n  " + "\n  ".join(s["reasons"]))
    for k in ["about_debt_collection", "conduct", "disputes", "sued", "has_lawyer", "minor", "language"]:
        print(f"  {k:<22} {s[k]}")
    for q in s["quotes"]:
        print(f'  > "{mask(q)}"')
    print("Not legal advice. Staff decide every route.")


if __name__ == "__main__":
    main()
