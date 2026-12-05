"""Streamlit app: an intake inbox for a (synthetic) PI firm, routed by the firm's own rules."""
import json
from pathlib import Path

import streamlit as st

from pi_intake.pipeline import screen

ROOT = Path(__file__).resolve().parent
ORDER = {"urgent_review": 0, "attorney_review": 1, "needs_human": 2, "refer_out": 3}
ICON = {"urgent_review": "[TODAY]", "attorney_review": "[REVIEW]", "needs_human": "[CALL]", "refer_out": "[REFER?]"}

st.set_page_config(page_title="PI Intake Screener", layout="wide")
st.title("PI Intake Screener")
st.warning("Synthetic leads for an invented firm. Not legal advice. The 18-month line is the firm's own triage "
           "threshold, not a filing deadline. The tool never replies to the lead; staff decide every route.")

cases = [json.loads(l) for l in open(ROOT / "eval/test_cases.jsonl")]
rows = []
for c in cases:
    saved = json.loads((ROOT / f"data/saved/{c['id']}.json").read_text())
    sheet, _ = screen(c["input"]["text"], c["input"]["submitted_at"], c["input"]["form_state"], saved=saved)
    rows.append((c, sheet))
rows.sort(key=lambda x: (ORDER[x[1]["route"]], x[0]["id"]))

counts = {k: sum(1 for _, s in rows if s["route"] == k) for k in ORDER}
m = st.columns(4)
for col, k, name in zip(m, ORDER, ["Attorney today", "Attorney review", "Needs a person", "Suggest refer out"]):
    col.metric(name, counts[k])

for c, s in rows:
    with st.expander(f"{ICON[s['route']]} {s['route_label']}  |  {c['input']['text'][:90]}..."):
        a, b = st.columns([3, 2])
        a.write(c["input"]["text"])
        a.caption("Quotes the model pointed to (verbatim, checked in code):")
        for q in s["quotes"]:
            a.markdown(f"> {q}")
        b.write("**Why:** " + " ".join(s["reasons"]))
        b.table({"field": ["case type", "date", "injured", "treatment", "lawyer", "minor", "language", "state"],
                 "value": [s["case_type"], s["incident_date"] or s["date_kind"], s["injured"], s["treatment"],
                           s["represented"], str(s["minor"]), s["language"], s["state"]]})
