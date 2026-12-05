"""CSV in -> audit out. Code finds missed calls and callbacks; the model labels notes."""
import json
from pathlib import Path

from . import config
from .rules import Audit, Hours, find_missed, read_calls


def audit_log(csv_text: str, hours: dict, labeler=None, window_h: float | None = None,
              saved_labels: dict | None = None) -> tuple[Audit, dict]:
    """labeler: fn(notes) -> (labels, usage, latency). saved_labels: use stored labels, no API.
    Returns (audit, meta). Calls with no note are 'no_note'. Ids the model skipped are 'unclear'
    and listed in meta['missing_ids']."""
    calls = read_calls(csv_text)
    audit = find_missed(calls, Hours.parse(hours), window_h or config.CALLBACK_WINDOW_H)
    notes = {m.call.call_id: m.call.note for m in audit.missed if m.call.note}
    meta = {"usage": {"input_tokens": 0, "output_tokens": 0}, "latency_s": 0.0, "missing_ids": [],
            "reasons": {}}
    if saved_labels is not None:
        labels = saved_labels
    elif labeler is not None:
        labels, meta["usage"], meta["latency_s"] = labeler(notes)
    else:
        labels = {}
    for m in audit.missed:
        cid = m.call.call_id
        if not m.call.note:
            m.label = "no_note"
        elif cid in labels:
            m.label = labels[cid]["label"]
            meta["reasons"][cid] = labels[cid].get("reason", "")
        else:
            m.label = "unclear"
            meta["missing_ids"].append(cid)
    meta["extra_ids"] = sorted(set(labels) - set(notes))
    return audit, meta


def summary(audit: Audit) -> dict:
    lost = audit.lost_leads
    return {
        "inbound": audit.inbound,
        "missed": len(audit.missed),
        "missed_after_hours": sum(m.after_hours for m in audit.missed),
        "job_requests_missed": len(audit.by_label("job_request")),
        "lost_leads": len(lost),
        "lost_leads_after_hours": sum(m.after_hours for m in lost),
        "lost_leads_callback_tried": sum(m.callback_tried for m in lost),
        "lost_lead_numbers": len({m.call.caller for m in lost}),
        "not_a_lead": len(audit.by_label("not_a_lead")),
        "status_question": len(audit.by_label("status_question")),
        "unclear": len(audit.by_label("unclear")),
        "no_note": len(audit.by_label("no_note")),
        "lost_by_source": _count(m.call.source for m in lost),
    }


def _count(items):
    out = {}
    for i in items:
        out[i] = out.get(i, 0) + 1
    return dict(sorted(out.items(), key=lambda kv: -kv[1]))


def load_hours() -> dict:
    return json.loads((config.ROOT / "data" / "hours.json").read_text())


def saved_path(log_name: str) -> Path:
    return config.ROOT / "data" / "saved" / f"{log_name}.json"
