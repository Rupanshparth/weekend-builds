"""Streamlit app: pick a sample month (or upload an export), see the leak report."""
import json
from pathlib import Path

import streamlit as st

from lead_leak.pipeline import audit_log, load_hours, saved_path, summary
from lead_leak.rules import dollars_at_risk
from lead_leak.report import lost_rows

ROOT = Path(__file__).resolve().parent
st.set_page_config(page_title="Lead Leak Audit", layout="wide")
st.title("Lead Leak Audit")
st.caption("Synthetic call-tracking exports for invented HVAC/plumbing companies. Phone numbers are fictional (555-01xx).")

samples = sorted(p.stem for p in (ROOT / "data/logs").glob("*.csv"))
COMPANIES = ["Ridgeway Heating & Air", "Copperline Plumbing", "Bluestem HVAC", "Northgate Comfort", "Harlow Home Services"]


def pretty(name):  # invented company names for the sample months (synthetic data)
    i = int(name.split("-")[1])
    return f"{COMPANIES[i % 5]} · sample month {i} (synthetic)"
c1, c2, c3 = st.columns([2, 1, 1])
pick = c1.selectbox("Client call log", samples, index=samples.index("log-09") if "log-09" in samples else 0,
                    format_func=pretty)
close = c2.number_input("Close rate on booked calls (%)", 0, 100, value=0, help="Leave 0 to hide $")
ticket = c3.number_input("Average ticket ($)", 0, 100000, value=0, help="Leave 0 to hide $")
upload = st.file_uploader("Or upload your own export (live labels need an API key)", type="csv")

if st.button("Run audit", type="primary"):
    if upload is not None:
        from openai import OpenAI
        from lead_leak.classify import classify
        from lead_leak.usage import check_budget, log_call
        client = OpenAI()

        def labeler(notes):
            check_budget()
            return classify(client, notes)
        audit, meta = audit_log(upload.getvalue().decode(), load_hours(), labeler=labeler)
        log_call({"run_id": "app", "log": upload.name, **meta["usage"], "latency_s": round(meta["latency_s"], 2)})
    else:
        text = (ROOT / "data/logs" / f"{pick}.csv").read_text()
        audit, meta = audit_log(text, load_hours(), saved_labels=json.loads(saved_path(pick).read_text()))
    s = summary(audit)
    money = dollars_at_risk(s["lost_leads"], close / 100 if close else None, ticket or None)
    st.header(f"{s['lost_leads']} job requests missed and never reached within 24 h")
    m = st.columns(4)
    m[0].metric("Lost leads, after hours", s["lost_leads_after_hours"])
    m[1].metric("Callback tried, not reached", s["lost_leads_callback_tried"])
    m[2].metric("Not leads (spam, vendors, admin)", s["not_a_lead"] + s["status_question"])
    m[3].metric("$ at risk", f"${money:,.0f}" if money is not None else "add inputs")
    st.dataframe(lost_rows(audit, meta["reasons"]), use_container_width=True, hide_index=True)
    if s["unclear"]:
        st.warning(f"{s['unclear']} voicemails were too unclear to call either way. A person should listen to them. Not counted.")
    st.caption(f"Inbound {s['inbound']}, missed {s['missed']}, no voicemail left {s['no_note']} (never counted as leads). "
               f"Lost by source: {', '.join(f'{k} {v}' for k, v in s['lost_by_source'].items())}")
