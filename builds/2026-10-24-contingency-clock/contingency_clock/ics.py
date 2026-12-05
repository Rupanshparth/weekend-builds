"""Calendar export. Only rows a human has approved are written."""
from datetime import datetime, timedelta, timezone

from .rules import DISCLAIMER


def _esc(s: str) -> str:
    return s.replace("\\", "\\\\").replace(";", "\;").replace(",", "\\,").replace("\n", "\\n")


def build_ics(approved: list[dict], doc: str) -> str:
    """approved: rows with id, label, deadline_date (ISO), deadline_time (HH:MM), quote, page, explanation.
    Times are floating local time (no timezone), i.e. 'local' to wherever the calendar is."""
    lines = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//contingency-clock//EN", "CALSCALE:GREGORIAN"]
    for r in approved:
        start = datetime.fromisoformat(f"{r['deadline_date']}T{r['deadline_time']}")
        desc = (f"{r['explanation']}\nClause (p.{r['page']}): \"{r['quote']}\"\nSource: {doc}\n{DISCLAIMER}")
        lines += ["BEGIN:VEVENT", f"UID:contingency-clock-{doc}-{r['id']}",
                  f"DTSTAMP:{datetime.now(timezone.utc):%Y%m%dT%H%M%SZ}",
                  f"DTSTART:{start:%Y%m%dT%H%M%S}", f"DTEND:{start + timedelta(minutes=30):%Y%m%dT%H%M%S}",
                  f"SUMMARY:{_esc(r['label'] + ' deadline')}", f"DESCRIPTION:{_esc(desc)}",
                  "BEGIN:VALARM", "TRIGGER:-P1D", "ACTION:DISPLAY", f"DESCRIPTION:{_esc(r['label'])} due tomorrow",
                  "END:VALARM", "END:VEVENT"]
    lines.append("END:VCALENDAR")
    return "\r\n".join(lines) + "\r\n"
