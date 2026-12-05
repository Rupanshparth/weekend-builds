"""The one documented rule set. All date math lives here, in plain code.

The model never computes a date. It only reads (number, unit, anchor) off the
page; this module turns those into a deadline and a human-readable reason.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date, time, timedelta

RULES_VERSION = "1.0"
DEFAULT_TIME = time(17, 0)

RULES_TEXT = [
    "Day 0 is the Date of Acceptance. Day 1 is the next calendar day.",
    "A number of days is counted in CALENDAR days unless the clause says BUSINESS days. "
    "If the clause says only \"days\", no date is computed and the row is flagged.",
    "A business day is any day except Saturday, Sunday, and a US federal holiday "
    "(a holiday on a Saturday is observed Friday, on a Sunday is observed Monday).",
    "A calendar-day deadline that lands on a non-business day rolls forward to the next business day.",
    "A business-day deadline is the Nth business day after Day 0 (non-business days are skipped).",
    "Deadline time is 5:00 PM local time unless the clause states a time.",
    "A date written out in the clause (\"on or before December 4, 2026\") is used as written, with no rolling.",
    "Only these anchors are supported: the Date of Acceptance, or a date written in the clause. "
    "Anything else (\"after Buyer receives...\") is flagged.",
    "Flagged, never guessed: missing or unreadable Date of Acceptance, no calendar/business unit, "
    "conflicting numbers between body and addendum, digits that disagree with the words, "
    "handwritten edits, unsupported anchor.",
]

DISCLAIMER = ("Synthetic sample data. These dates must be confirmed by the listing agent or "
              "transaction coordinator against the signed contract. Not legal advice.")


# ---- US federal holidays (observed dates) --------------------------------

def _nth_weekday(year: int, month: int, weekday: int, n: int) -> date:
    d = date(year, month, 1)
    d += timedelta(days=(weekday - d.weekday()) % 7)
    return d + timedelta(weeks=n - 1)


def _last_weekday(year: int, month: int, weekday: int) -> date:
    d = date(year + (month == 12), month % 12 + 1, 1) - timedelta(days=1)
    return d - timedelta(days=(d.weekday() - weekday) % 7)


def _observed(d: date) -> date:
    if d.weekday() == 5:
        return d - timedelta(days=1)
    if d.weekday() == 6:
        return d + timedelta(days=1)
    return d


def federal_holidays(year: int) -> dict[date, str]:
    """Observed federal holidays that fall in `year`."""
    fixed = [(1, 1, "New Year's Day"), (6, 19, "Juneteenth"), (7, 4, "Independence Day"),
             (11, 11, "Veterans Day"), (12, 25, "Christmas Day")]
    out: dict[date, str] = {}
    for y in (year - 1, year, year + 1):  # Jan 1 can be observed on Dec 31
        for m, d, name in fixed:
            obs = _observed(date(y, m, d))
            if obs.year == year:
                out[obs] = name + (" (observed)" if obs != date(y, m, d) else "")
        movable = {
            _nth_weekday(y, 1, 0, 3): "Martin Luther King Jr. Day",
            _nth_weekday(y, 2, 0, 3): "Washington's Birthday",
            _last_weekday(y, 5, 0): "Memorial Day",
            _nth_weekday(y, 9, 0, 1): "Labor Day",
            _nth_weekday(y, 10, 0, 2): "Columbus Day",
            _nth_weekday(y, 11, 3, 4): "Thanksgiving Day",
        }
        for d, name in movable.items():
            if d.year == year:
                out[d] = name
    return out


def holiday_name(d: date) -> str | None:
    return federal_holidays(d.year).get(d)


def is_business_day(d: date) -> bool:
    return d.weekday() < 5 and holiday_name(d) is None


def _why_skipped(d: date) -> str:
    h = holiday_name(d)
    if h:
        return f"{d:%a %b} {d.day} ({h})"
    return f"{d:%a %b} {d.day}"


# ---- the computation -----------------------------------------------------

@dataclass
class Computed:
    deadline: date
    naive: date           # acceptance + N calendar days, no rolling, no skipping
    explanation: str
    skipped: list[str]


def compute(acceptance: date, number: int, unit: str) -> Computed:
    """unit is "calendar" or "business". Raises ValueError for anything else."""
    if unit not in ("calendar", "business"):
        raise ValueError(f"unit must be calendar or business, got {unit!r}")
    if number < 0:
        raise ValueError("number must be >= 0")
    naive = acceptance + timedelta(days=number)

    if unit == "calendar":
        d = naive
        skipped = []
        while not is_business_day(d):
            skipped.append(_why_skipped(d))
            d += timedelta(days=1)
        if not skipped:
            return Computed(d, naive, f"Day {number} after acceptance. Lands on a business day.", [])
        return Computed(
            d, naive,
            f"Day {number} is {_why_skipped(naive)}, not a business day. Rolled forward to {d:%a %b} {d.day}. "
            f"Skipped: {', '.join(skipped)}.", skipped)

    d, counted, skipped = acceptance, 0, []
    while counted < number:
        d += timedelta(days=1)
        if is_business_day(d):
            counted += 1
        else:
            skipped.append(_why_skipped(d))
    msg = f"Business day {number} after acceptance."
    if skipped:
        msg += f" Skipped: {', '.join(skipped)}."
    if d != naive:
        msg += f" A plain {number}-day count would give {naive:%a %b} {naive.day}."
    return Computed(d, naive, msg, skipped)
