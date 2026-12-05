"""All counting. No model here. Every rule is stated in the README."""
from __future__ import annotations

import csv
import io
from dataclasses import dataclass, field
from datetime import datetime, time, timedelta

DAYS = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"]


@dataclass
class Call:
    call_id: str
    ts: datetime
    caller: str
    direction: str      # in | out
    status: str         # answered | missed | voicemail
    duration_s: int
    source: str
    note: str


@dataclass
class Hours:
    """day -> (open, close) or None if closed."""
    days: dict

    @classmethod
    def parse(cls, spec: dict) -> "Hours":
        out = {}
        for d in DAYS:
            v = spec.get(d)
            if not v:
                out[d] = None
            else:
                a, b = v.split("-")
                out[d] = (time.fromisoformat(a), time.fromisoformat(b))
        return cls(out)

    def is_open(self, ts: datetime) -> bool:
        w = self.days[DAYS[ts.weekday()]]
        return bool(w) and w[0] <= ts.time() < w[1]


def read_calls(text: str) -> list[Call]:
    rows = csv.DictReader(io.StringIO(text))
    calls = []
    for r in rows:
        calls.append(Call(
            call_id=r["call_id"].strip(), ts=datetime.fromisoformat(r["start_time"].strip()),
            caller=normalize(r["caller"]), direction=r["direction"].strip().lower(),
            status=r["status"].strip().lower(), duration_s=int(r["duration_s"] or 0),
            source=(r.get("source") or "unknown").strip() or "unknown", note=(r.get("note") or "").strip()))
    calls.sort(key=lambda c: c.ts)
    return calls


def normalize(number: str) -> str:
    digits = "".join(ch for ch in number if ch.isdigit())
    return digits[-10:]


@dataclass
class MissedCall:
    call: Call
    after_hours: bool
    reached: bool                # answered inbound or answered callback within the window
    first_contact_min: float | None
    callback_tried: bool = False # an outbound call to them in the window that wasn't answered
    label: str = ""              # filled from the model, or no_note


@dataclass
class Audit:
    inbound: int
    missed: list[MissedCall] = field(default_factory=list)

    def by_label(self, label: str) -> list[MissedCall]:
        return [m for m in self.missed if m.label == label]

    @property
    def lost_leads(self) -> list[MissedCall]:
        return [m for m in self.missed if m.label == "job_request" and not m.reached]


def find_missed(calls: list[Call], hours: Hours, window_h: float) -> Audit:
    """Missed inbound calls (missed or voicemail), with after-hours and whether the caller was
    reached later: an answered inbound call from them, or an answered outbound call to them,
    within window_h hours."""
    inbound = [c for c in calls if c.direction == "in"]
    audit = Audit(inbound=len(inbound))
    window = timedelta(hours=window_h)
    for c in inbound:
        if c.status == "answered":
            continue
        later = [o for o in calls if o.caller == c.caller and c.ts < o.ts <= c.ts + window
                 and o.status == "answered"]
        first = min(later, key=lambda o: o.ts) if later else None
        tried = any(o.caller == c.caller and o.direction == "out" and c.ts < o.ts <= c.ts + window
                    and o.status != "answered" for o in calls)
        audit.missed.append(MissedCall(
            call=c, after_hours=not hours.is_open(c.ts), reached=first is not None,
            first_contact_min=round((first.ts - c.ts).total_seconds() / 60, 1) if first else None,
            callback_tried=tried and first is None))
    return audit


def dollars_at_risk(lost: int, close_rate: float | None, avg_ticket: float | None) -> float | None:
    if close_rate is None or avg_ticket is None:
        return None
    return round(lost * close_rate * avg_ticket, 2)
