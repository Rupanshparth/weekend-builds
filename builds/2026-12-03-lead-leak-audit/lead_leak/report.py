"""Plain-text and table views of an audit. Shared by the CLI and the app."""
from .rules import Audit, dollars_at_risk


def lost_rows(audit: Audit, reasons: dict) -> list[dict]:
    rows = []
    for m in sorted(audit.lost_leads, key=lambda m: m.call.ts):
        rows.append({"when": m.call.ts.strftime("%a %b %d %H:%M"), "caller": m.call.caller[-4:].rjust(10, "*"),
                     "source": m.call.source, "after hours": "yes" if m.after_hours else "",
                     "callback": "tried, not reached" if m.callback_tried else "none in 24 h",
                     "voicemail": m.call.note, "why it counts": reasons.get(m.call.call_id, "")})
    return rows


def text_report(s: dict, rows: list[dict], close_rate=None, ticket=None) -> str:
    money = dollars_at_risk(s["lost_leads"], close_rate, ticket)
    lines = [
        f"{s['lost_leads']} job requests were missed and never reached within 24 h "
        f"({s['lost_leads_after_hours']} after hours, {s['lost_leads_callback_tried']} had a callback that wasn't answered).",
        f"Inbound calls: {s['inbound']}. Missed: {s['missed']} ({s['missed_after_hours']} after hours).",
        f"Missed calls that were not leads: {s['not_a_lead']} spam/vendor/other, {s['status_question']} existing-job questions.",
        f"Needs a human (unclear voicemail): {s['unclear']}. No voicemail left: {s['no_note']} (not counted as leads).",
        "Lost by source: " + ", ".join(f"{k} {v}" for k, v in s["lost_by_source"].items()),
        f"$ at risk: {'$' + format(money, ',.0f') if money is not None else 'enter close rate and average ticket to see this'}",
        "",
    ]
    for r in rows:
        lines.append(f"  {r['when']}  {r['source']:<11} {r['after hours'] and 'AFTER HOURS':<11} {r['callback']:<18} {r['voicemail'][:70]}")
    return "\n".join(lines)
