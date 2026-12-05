"""Pick 30 real crash narratives from NHTSA's public complaints file (US government, public domain).

    curl -O https://static.nhtsa.gov/odi/ffdd/cmpl/COMPLAINTS_RECEIVED_2025-2026.zip && unzip it
    python scripts/make_nhtsa_set.py COMPLAINTS_RECEIVED_2025-2026.txt

Selection (fixed seed): CRASH = Y, description 250-1200 characters, 15 with INJURED > 0 and 15 with
INJURED = 0. The injury label is NHTSA's own field (consumer-reported), not mine.
Field numbers from https://static.nhtsa.gov/odi/ffdd/cmpl/CMPL.txt.
"""
import csv
import json
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
F_CMPLID, F_CRASH, F_FAILDATE, F_INJURED, F_STATE, F_LDATE, F_CDESCR = 0, 6, 7, 9, 13, 16, 19

csv.field_size_limit(10_000_000)
inj, no = [], []
with open(sys.argv[1], encoding="latin-1") as f:
    for row in csv.reader(f, delimiter="\t", quoting=csv.QUOTE_NONE):
        if len(row) < 20 or row[F_CRASH] != "Y":
            continue
        text = row[F_CDESCR].strip()
        if not 250 <= len(text) <= 1200:
            continue
        try:
            n = int(row[F_INJURED] or 0)
        except ValueError:
            continue
        rec = {"cmplid": row[F_CMPLID], "faildate": row[F_FAILDATE], "ldate": row[F_LDATE],
               "injured_count": n, "state": row[F_STATE], "text": text}
        (inj if n > 0 else no).append(rec)
r = random.Random(20261203)
pick = r.sample(inj, 15) + r.sample(no, 15)
out = ROOT / "data" / "nhtsa" / "nhtsa_30.jsonl"
with open(out, "w") as f:
    for i, p in enumerate(pick, 1):
        p["id"] = f"nhtsa-{i:02d}"
        f.write(json.dumps(p) + "\n")
print(f"pool: {len(inj)} injured, {len(no)} not; wrote {out}")
