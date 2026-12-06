"""Streamlit app: intake inbox for a consumer-protection law firm (invented), real CFPB complaints."""
import json
from pathlib import Path

import streamlit as st

from debt_intake.cases import load
from debt_intake.mask import mask
from debt_intake.pipeline import screen

ROOT = Path(__file__).resolve().parent
ORDER = {"attorney_today": 0, "attorney_review": 1, "needs_human": 2, "not_our_area": 3}
TAG = {"attorney_today": "[TODAY]", "attorney_review": "[REVIEW]", "needs_human": "[CALL]", "not_our_area": "[NOT OURS?]"}
NICE = {"repeated_calls": "calls over and over", "contact_after_stop": "kept calling after told to stop",
        "third_party_contact": "contacted employer or family", "threat_legal_action": "threatened to sue or garnish",
        "impersonation_or_scam": "posed as lawyer/police, or a scam", "no_validation_or_notice": "no notice or proof of the debt",
        "credit_reporting": "on their credit report", "not_mine": "not their debt", "identity_theft": "identity theft",
        "paid_or_settled": "already paid", "bankruptcy_discharged": "wiped out in bankruptcy", "too_old": "too old",
        "wrong_amount": "wrong amount"}

st.set_page_config(page_title="Debt-Collection Intake", layout="wide")
st.title("Debt-collection intake inbox")
st.caption("Real complaints from the CFPB public database (company names hidden) + 6 written test messages. "
           "Invented firm. Not legal advice: the tool never replies; staff decide every route.")

rows = []
for c in load():
    p = ROOT / f"data/saved/{c['id']}.json"
    if p.exists():
        s, _ = screen(mask(c["input"]["text"]), saved=json.loads(p.read_text()))
        rows.append((c, s))
rows.sort(key=lambda x: (ORDER[x[1]["route"]], x[0]["id"]))
m = st.columns(4)
for col, k, name in zip(m, ORDER, ["Attorney today", "Attorney review", "Needs a person", "Not ours?"]):
    col.metric(name, sum(1 for _, s in rows if s["route"] == k))

for c, s in rows:
    text = mask(c["input"]["text"]).replace("$", "\\$")
    with st.expander(f"{TAG[s['route']]} {s['route_label']}  |  {' '.join(text.split())[:80]}..."):
        a, b = st.columns([3, 2])
        a.write(text)
        a.caption("Quotes the AI pointed to (checked word for word in code):")
        for q in s["quotes"]:
            a.markdown("> " + mask(q).replace("$", "\\$"))
        b.markdown("**What the collector did**\n" + ("\n".join(f"- {NICE[x]}" for x in s["conduct"]) or "- nothing stated"))
        b.markdown("**Why they say they don't owe it**\n" + ("\n".join(f"- {NICE[x]}" for x in s["disputes"]) or "- not stated"))
        b.markdown(f"**Sued:** {s['sued']}  ·  **Has a lawyer:** {s['has_lawyer']}")
