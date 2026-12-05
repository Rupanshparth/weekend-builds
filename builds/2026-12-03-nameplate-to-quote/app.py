"""Streamlit app: homeowner sends a photo of the outdoor unit's plate, the shop gets a size and a quote tier."""
import json
from pathlib import Path

import streamlit as st

from nameplate.pipeline import read_plate

ROOT = Path(__file__).resolve().parent
st.set_page_config(page_title="Nameplate-to-Quote", layout="wide")
st.title("Nameplate-to-Quote")
st.warning("Synthetic plates from invented brands, invented decoding rules and an illustrative price sheet. "
           "Real plates are dirtier and harder; this does not show accuracy on real photos.")

cases = {json.loads(l)["id"]: json.loads(l) for l in open(ROOT / "eval/test_cases.jsonl")}
names = sorted(cases)
pick = st.selectbox("Homeowner photo", names, index=names.index("plate-16"))
up = st.file_uploader("Or upload a photo (live read needs an API key)", type=["jpg", "jpeg", "png"])

left, right = st.columns([3, 2])
if up is not None:
    left.image(up.getvalue(), use_container_width=True)
else:
    left.image(str(ROOT / cases[pick]["input"]["image"]), use_container_width=True)

if right.button("Read plate", type="primary"):
    if up is not None:
        from openai import OpenAI
        from nameplate.extract import extract
        from nameplate.usage import check_budget, log_call
        check_budget()
        plate, usage, lat = extract(OpenAI(), up.getvalue())
        log_call({"run_id": "app", "photo": up.name, **usage, "latency_s": round(lat, 2)})
        res = read_plate(plate.model_dump())
    else:
        res = read_plate(json.loads((ROOT / f"data/saved/{pick}.json").read_text()))
    if res["tons"] is None:
        right.error("Need a clearer photo of the model number. No size guessed, no quote.")
    else:
        right.success(f"{res['tons']:g} ton  ·  Tier {res['tier']}")
    for n in res["notes"]:
        right.write("• " + n)
    right.table({"field": ["brand", "model", "serial", "refrigerant", "built"],
                 "read": [res["brand"], res["model"] or "not readable", res["serial"] or "not readable",
                          res["refrigerant"] or "not readable", res["year"] or "unknown"]})
