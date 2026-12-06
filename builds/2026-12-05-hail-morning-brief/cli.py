"""Hail Morning Brief CLI.

    python cli.py 250423           # saved reads, no key
"""
import json
import sys
from pathlib import Path

from hail.brief import brief
from hail.day import load_day

ROOT = Path(__file__).resolve().parent
day = sys.argv[1] if len(sys.argv) > 1 else "250423"
rows = load_day(day)
reads = {r["row"]: r for r in json.loads((ROOT / f"data/saved/day-{day}.json").read_text())}
out = brief([{**r, **reads[r["row"]]} for r in rows])
print(f"{len(rows)} hail reports, {len(out)} counties, {sum(c['status'] == 'worth a look' for c in out)} worth a look")
for c in out[:10]:
    print(f"  {c['status']:<13} {c['county']}, {c['state']}  up to {c['max_in']:.2f} in  reports {c['reports']}  "
          f"damage {c['damage'] or '-'}  {'; '.join(c['flags'])}")
