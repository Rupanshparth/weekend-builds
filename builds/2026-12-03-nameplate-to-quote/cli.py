"""Nameplate-to-Quote CLI.

    python cli.py plate-16 --saved        # sample photo, saved read, no key
    python cli.py path/to/photo.jpg       # live (needs a key)
"""
import argparse
import json
from pathlib import Path

from nameplate.pipeline import read_plate

ROOT = Path(__file__).resolve().parent


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("photo")
    ap.add_argument("--saved", action="store_true")
    a = ap.parse_args()
    if a.saved:
        res = read_plate(json.loads((ROOT / f"data/saved/{a.photo}.json").read_text()))
    else:
        from openai import OpenAI
        from nameplate.extract import extract
        from nameplate.usage import check_budget, log_call
        check_budget()
        plate, usage, lat = extract(OpenAI(), Path(a.photo).read_bytes())
        log_call({"run_id": "cli", "photo": Path(a.photo).name, **usage, "latency_s": round(lat, 2)})
        res = read_plate(plate.model_dump())
    print("NEED A CLEARER PHOTO" if res["tons"] is None else f"{res['tons']:g} TON, TIER {res['tier']}")
    for n in res["notes"]:
        print("  " + n)
    print(f"  read: {res['brand']} | model {res['model']} | serial {res['serial']} | {res['refrigerant']}")


if __name__ == "__main__":
    main()
