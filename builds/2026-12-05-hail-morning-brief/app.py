"""Streamlit: yesterday's hail, ranked by county for a roofing company. Real NOAA SPC reports."""
import json
from datetime import datetime
from pathlib import Path

import streamlit as st

from hail.brief import brief
from hail.day import load_day

ROOT = Path(__file__).resolve().parent
DAYS = sorted(p.stem.split("-")[1] for p in (ROOT / "data/saved").glob("day-*.json"))
NICE = {"vehicle": "cars", "window": "windows", "roof_or_building": "roofs/buildings", "crop_or_tree": "trees/crops",
        "property_other": "other property", "unspecified": "damage (unspecified)"}

st.set_page_config(page_title="Hail Morning Brief", layout="wide")
st.title("Hail morning brief")
st.caption("Real NOAA Storm Prediction Center hail reports (1 inch and up). The AI reads each report's comment; "
           "plain code ranks counties. Preliminary data: check before sending crews.")
day = st.selectbox("Storm day", DAYS, format_func=lambda d: datetime.strptime(d, "%y%m%d").strftime("%B %-d, %Y"))
rows = load_day(day)
reads = {r["row"]: r for r in json.loads((ROOT / f"data/saved/day-{day}.json").read_text())}
out = brief([{**r, **reads[r["row"]]} for r in rows])
m = st.columns(3)
m[0].metric("Hail reports", len(rows))
m[1].metric("Counties hit", len(out))
m[2].metric("Worth a look", sum(c["status"] == "worth a look" for c in out))
for c in out:
    tag = "[WORTH A LOOK]" if c["status"] == "worth a look" else "[CHECK FIRST]"
    dmg = (" · damage: " + ", ".join(NICE[d] for d in c["damage"])) if c["damage"] else ""
    with st.expander(f"{tag} {c['county']} County, {c['state']}: up to {c['max_in']:.2f} in, {c['reports']} report(s){dmg}"):
        if c["flags"]:
            st.write("**Flags:** " + "; ".join(c["flags"]))
        for r in rows:
            if (r["county"], r["state"]) == (c["county"], c["state"]):
                s = reads[r["row"]]["source"].replace("_", " ")
                st.markdown(f"- {r['size_hundredths'] / 100:.2f} in · {r['location']} · *{s}* · {r['comment']}")
