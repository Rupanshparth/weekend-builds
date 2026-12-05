"""Hand-computed checks for the counting rules. No API."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from lead_leak.pipeline import audit_log, summary  # noqa: E402
from lead_leak.rules import Hours, dollars_at_risk, normalize  # noqa: E402

HOURS = {"mon": "08:00-17:00", "tue": "08:00-17:00", "wed": "08:00-17:00", "thu": "08:00-17:00",
         "fri": "08:00-17:00", "sat": None, "sun": None}

# 2026-11-02 is a Monday. 2026-11-07 is a Saturday.
CSV = """call_id,start_time,caller,direction,status,duration_s,source,note
A1,2026-11-02T09:00,(214) 555-0101,in,answered,120,google_ads,
A2,2026-11-02T18:30,(214) 555-0102,in,voicemail,30,google_ads,furnace out
A3,2026-11-02T19:00,(214) 555-0102,out,answered,200,,
A4,2026-11-03T10:00,(214) 555-0103,in,missed,0,google_lsa,
A5,2026-11-03T11:00,(214) 555-0104,in,voicemail,20,organic,quote please
A6,2026-11-03T12:00,(214) 555-0104,out,missed,0,,
A7,2026-11-07T10:00,214-555-0105,in,voicemail,25,google_ads,ac dead
A8,2026-11-09T10:00,(214) 555-0105,out,answered,100,,
A9,2026-11-04T08:00,(214) 555-0106,in,voicemail,25,organic,spam pitch
"""

LABELS = {"A2": {"label": "job_request"}, "A5": {"label": "job_request"},
          "A7": {"label": "job_request"}, "A9": {"label": "not_a_lead"}}


def run():
    return audit_log(CSV, HOURS, saved_labels=LABELS, window_h=24)


def test_missed_count():
    audit, _ = run()
    assert audit.inbound == 6
    assert sorted(m.call.call_id for m in audit.missed) == ["A2", "A4", "A5", "A7", "A9"]


def test_after_hours():
    audit, _ = run()
    ah = {m.call.call_id: m.after_hours for m in audit.missed}
    assert ah == {"A2": True, "A4": False, "A5": False, "A7": True, "A9": False}  # 08:00 is open


def test_callback_rules():
    audit, _ = run()
    m = {x.call.call_id: x for x in audit.missed}
    assert m["A2"].reached and m["A2"].first_contact_min == 30.0
    assert not m["A5"].reached and m["A5"].callback_tried          # callback not answered
    assert not m["A7"].reached and not m["A7"].callback_tried       # answered after 48 h, outside window


def test_lost_leads():
    audit, _ = run()
    assert sorted(m.call.call_id for m in audit.lost_leads) == ["A5", "A7"]
    s = summary(audit)
    assert s["lost_leads"] == 2 and s["lost_leads_after_hours"] == 1
    assert s["lost_leads_callback_tried"] == 1 and s["no_note"] == 1 and s["not_a_lead"] == 1


def test_missing_id_becomes_unclear_and_never_a_lead():
    labels = {k: v for k, v in LABELS.items() if k != "A5"}
    audit, meta = audit_log(CSV, HOURS, saved_labels=labels, window_h=24)
    assert meta["missing_ids"] == ["A5"]
    assert [m.call.call_id for m in audit.lost_leads] == ["A7"]


def test_number_formats_match():
    assert normalize("214-555-0105") == normalize("(214) 555-0105") == "2145550105"


def test_dollars_hidden_without_inputs():
    assert dollars_at_risk(10, None, 400) is None
    assert dollars_at_risk(10, 0.5, None) is None
    assert dollars_at_risk(10, 0.5, 400) == 2000.0


def test_closed_day():
    h = Hours.parse(HOURS)
    from datetime import datetime
    assert not h.is_open(datetime(2026, 11, 7, 10, 0))
