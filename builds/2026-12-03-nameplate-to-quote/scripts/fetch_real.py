"""Download the public test photos listed in eval/real_sources.csv into data/real/ (gitignored).
The photos belong to their owners (mostly InspectApedia.com); they are used here for testing only
and are not redistributed. See each page_url for the source.

    python scripts/fetch_real.py
"""
import csv
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
out = ROOT / "data" / "real"
out.mkdir(parents=True, exist_ok=True)
for r in csv.DictReader(open(ROOT / "eval" / "real_sources.csv")):
    dest = out / f"{r['id']}.jpg"
    if dest.exists():
        continue
    req = urllib.request.Request(r["image_url"], headers={"User-Agent": "Mozilla/5.0 (weekend-builds eval)"})
    try:
        dest.write_bytes(urllib.request.urlopen(req, timeout=30).read())
        print("ok  ", r["id"])
    except Exception as e:  # noqa: BLE001 - a dead link is reported, not fatal
        print("FAIL", r["id"], e)
