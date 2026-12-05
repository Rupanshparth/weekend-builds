"""Contingency Clock. Streamlit UI: read a purchase agreement, review each deadline, approve, export .ics.

    streamlit run app.py
"""
import json
import sys
from datetime import date, datetime
from pathlib import Path

import pymupdf as fitz
import streamlit as st

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

from contingency_clock import config, rules  # noqa: E402
from contingency_clock.ics import build_ics  # noqa: E402

st.set_page_config(page_title="Contingency Clock", page_icon="📅", layout="wide")

CSS = """
<style>
.block-container {padding-top: 1.2rem; max-width: 1180px;}
.cc-banner {background:#fff7e0;border:1px solid #ecd48a;border-radius:8px;padding:.5rem .8rem;font-size:.85rem;color:#5c4a0b;margin-bottom:.8rem}
.cc-flag {background:#fdeceb;border:1px solid #e7a29d;border-radius:8px;padding:.55rem .8rem;color:#7a1a14;font-size:.92rem;margin:.3rem 0}
.cc-ok {color:#14633a;font-weight:600}
.cc-big {font-size:1.35rem;font-weight:700;line-height:1.2}
.cc-quote {border-left:3px solid #b9c2d0;padding-left:.7rem;color:#3b4252;font-size:.9rem;margin:.35rem 0}
.cc-why {font-size:.9rem;color:#2d3748}
.cc-muted {color:#6b7280;font-size:.82rem}
</style>
"""


@st.cache_data
def sample_index() -> dict:
    out = {}
    p = ROOT / "eval" / "test_cases.jsonl"
    if p.exists():
        for line in p.read_text().splitlines():
            c = json.loads(line)
            out[c["id"]] = c
    return out


def saved_path(doc_id: str) -> Path:
    return ROOT / "data" / "saved" / f"{doc_id}.json"


def fmt_dt(d_iso: str, t: str) -> str:
    d = date.fromisoformat(d_iso)
    hh = datetime.strptime(t, "%H:%M")
    return f"{d:%a %b} {d.day}, {d.year} · {hh:%-I:%M %p}"


def page_images(pdf_bytes: bytes, dpi: int = 80) -> list[bytes]:
    with fitz.open(stream=pdf_bytes, filetype="pdf") as doc:
        return [p.get_pixmap(dpi=dpi).tobytes("png") for p in doc]


st.markdown(CSS, unsafe_allow_html=True)
st.title("Contingency Clock")
st.caption("Reads a purchase agreement, shows every deadline with the clause it came from, and builds a calendar file only from rows you approve.")
st.markdown(f'<div class="cc-banner">{rules.DISCLAIMER}</div>', unsafe_allow_html=True)

samples = sample_index()
with st.sidebar:
    st.header("Contract")
    src = st.radio("Source", ["Sample contract", "Upload a PDF"], horizontal=True)
    pdf_bytes, doc_name, doc_id = None, None, None
    if src == "Sample contract":
        ids = sorted(samples) or sorted(p.stem for p in (ROOT / "data" / "contracts").glob("*.pdf"))
        doc_id = st.selectbox("Sample", ids, index=ids.index("cc-03") if "cc-03" in ids else 0,
                              format_func=lambda i: f"{i}: {samples[i]['description'][:60]}" if i in samples else i)
        doc_name = f"{doc_id}.pdf"
        pdf_bytes = (ROOT / "data" / "contracts" / doc_name).read_bytes()
    else:
        up = st.file_uploader("Purchase agreement (PDF)", type="pdf")
        if up:
            pdf_bytes, doc_name, doc_id = up.getvalue(), up.name, None
    has_saved = bool(doc_id) and saved_path(doc_id).exists()
    mode = st.radio("How to read it", ["Saved result (free)", f"Run {config.MODEL} now"], index=0 if has_saved else 1,
                    disabled=not has_saved,
                    help="Saved results come from the eval run on the sample contracts. Live reads cost about $0.02 each.")
    go = st.button("Read contract", type="primary", disabled=pdf_bytes is None, use_container_width=True)
    with st.expander("Counting rules (v" + rules.RULES_VERSION + ")", expanded=False):
        for r in rules.RULES_TEXT:
            st.markdown(f"- {r}")

state = st.session_state
if go and pdf_bytes:
    if has_saved and mode.startswith("Saved"):
        state["analysis"] = json.loads(saved_path(doc_id).read_text())
        state["analysis"]["_live"] = False
    else:
        from contingency_clock.pipeline import analyze
        tmp = ROOT / "logs" / "_upload.pdf"
        tmp.parent.mkdir(exist_ok=True)
        tmp.write_bytes(pdf_bytes)
        with st.spinner(f"Reading pages with {config.MODEL}..."):
            try:
                state["analysis"] = {**analyze(str(tmp), run_id="app", doc_name=doc_name).to_dict(), "_live": True}
            except Exception as e:  # noqa: BLE001
                st.error(f"Could not read the contract: {e}")
                state.pop("analysis", None)
    state["pdf_bytes"] = pdf_bytes
    for k in [k for k in state if str(k).startswith(("ok::", "man::"))]:
        del state[k]

a = state.get("analysis")
if not a:
    st.info("Pick a sample contract and press **Read contract**. Try cc-03: ten business days from an acceptance the week of Thanksgiving.")
    st.stop()

rows = a["rows"]
acc = a["acceptance_date"]
c1, c2, c3 = st.columns([2.2, 1, 1])
with c1:
    if acc:
        d = date.fromisoformat(acc)
        st.markdown(f"**Date of Acceptance (day 0):** {d:%A, %B} {d.day}, {d.year}" + (f" · page {a['acceptance_page']}" if a.get("acceptance_page") else ""))
    else:
        st.markdown(f'<div class="cc-flag"><b>Date of Acceptance: not usable ({a["acceptance_status"]}).</b> '
                    'Every deadline that counts from acceptance is held for a human.</div>', unsafe_allow_html=True)
with c2:
    st.metric("Rows", len(rows))
with c3:
    st.metric("Need a human", sum(r["status"] == "needs_review" for r in rows))
if a.get("usage"):
    u = a["usage"]
    st.markdown(f'<div class="cc-muted">{a["doc"]}: {u.get("input_tokens", 0):,} in / {u.get("output_tokens", 0):,} out tokens, '
                f'${u.get("cost_usd", 0):.4f}, {a.get("latency_s", 0):.1f}s'
                f'{"" if a.get("_live") else " (saved result from an eval run)"}</div>', unsafe_allow_html=True)
st.divider()

approved = []
for r in rows:
    key = f"{a['doc']}::{r['id']}"
    flagged = r["status"] == "needs_review"
    left, mid = st.columns([0.9, 5])
    row_out = dict(r)
    with mid:
        st.markdown(f"**{r['label']}**")
        if flagged:
            reasons = "".join(f"<li>{f['message']}</li>" for f in r["flags"])
            st.markdown(f'<div class="cc-flag"><b>Needs a human. No date was guessed.</b><ul style="margin:.3rem 0 0 1rem">{reasons}</ul></div>',
                        unsafe_allow_html=True)
            m1, m2 = st.columns([1, 1])
            manual = m1.date_input("Enter the date yourself after checking the contract", value=None, key=f"man::{key}")
            manual_t = m2.time_input("Time", value=datetime.strptime("17:00", "%H:%M").time(), key=f"mant::{key}")
            if manual:
                row_out.update(deadline_date=manual.isoformat(), deadline_time=manual_t.strftime("%H:%M"),
                               explanation="Entered by the reviewer. The contract was ambiguous: "
                                           + "; ".join(f["message"] for f in r["flags"]))
        else:
            st.markdown(f'<div class="cc-big">{fmt_dt(r["deadline_date"], r["deadline_time"])}</div>', unsafe_allow_html=True)
            st.markdown(f'<div class="cc-why"><b>Rule:</b> {r["counting_rule"]}<br><b>Why this date:</b> {r["explanation"]}</div>',
                        unsafe_allow_html=True)
        st.markdown(f'<div class="cc-quote">"{r["quote"]}" <span class="cc-muted">(page {r["page"]})</span></div>', unsafe_allow_html=True)
        for q in r.get("alt_quotes", []):
            st.markdown(f'<div class="cc-quote">Also: "{q}"</div>', unsafe_allow_html=True)
    can_approve = bool(row_out.get("deadline_date"))
    with left:
        ok = st.checkbox("Approve", key=f"ok::{key}", disabled=not can_approve,
                         help=None if can_approve else "Enter a date yourself first.")
    if ok and can_approve:
        approved.append(row_out)
    st.divider()

st.subheader("Calendar")
st.write(f"{len(approved)} of {len(rows)} rows approved. Nothing is exported until you approve it.")
st.download_button(f"Download .ics ({len(approved)} approved)", data=build_ics(approved, a["doc"]) if approved else "",
                   file_name=f"contingency-clock-{Path(a['doc']).stem}.ics", mime="text/calendar",
                   disabled=not approved, type="primary")
with st.expander("Contract pages"):
    for i, img in enumerate(page_images(state["pdf_bytes"]), 1):
        st.image(img, caption=f"Page {i}", width=520)
st.caption(rules.DISCLAIMER)
