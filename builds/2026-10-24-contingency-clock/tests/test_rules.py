from datetime import date

import pytest

from contingency_clock.rules import compute, federal_holidays, is_business_day


def d(s):
    return date.fromisoformat(s)


# Expected values worked out by hand from a printed calendar, not by this code.
@pytest.mark.parametrize("acc,n,unit,want", [
    ("2026-11-16", 10, "business", "2026-12-01"),   # Thanksgiving demo
    ("2026-11-16", 10, "calendar", "2026-11-27"),   # day 10 = Thanksgiving, rolls to Fri
    ("2026-11-02", 5, "calendar", "2026-11-09"),    # Sat Nov 7 -> Mon Nov 9
    ("2026-11-12", 30, "calendar", "2026-12-14"),   # Sat Dec 12 -> Mon Dec 14
    ("2026-12-14", 10, "business", "2026-12-29"),   # Christmas + weekends skipped
    ("2026-12-14", 20, "calendar", "2027-01-04"),   # Sun Jan 3 -> Mon Jan 4
    ("2027-01-11", 5, "business", "2027-01-19"),    # MLK day Jan 18
    ("2027-06-30", 3, "business", "2027-07-06"),    # Jul 4 is Sunday, observed Mon Jul 5
    ("2027-06-30", 5, "calendar", "2027-07-06"),    # day 5 = observed holiday, rolls
    ("2026-11-10", 1, "business", "2026-11-12"),    # Veterans Day Nov 11
    ("2026-11-04", 5, "business", "2026-11-12"),
    ("2026-11-02", 0, "business", "2026-11-02"),
])
def test_known(acc, n, unit, want):
    assert compute(d(acc), n, unit).deadline == d(want)


def test_demo_explanation_names_holiday_and_weekend():
    c = compute(d("2026-11-16"), 10, "business")
    assert c.naive == d("2026-11-26")
    text = c.explanation
    assert "Thu Nov 26 (Thanksgiving Day)" in text and "Sat Nov 21" in text


def test_holidays_2026_2027():
    h = federal_holidays(2026)
    assert d("2026-11-26") in h and d("2026-10-12") in h and d("2026-12-25") in h
    assert d("2027-07-05") in federal_holidays(2027)      # observed
    assert d("2027-06-18") in federal_holidays(2027)      # Juneteenth Sat -> Fri
    assert d("2027-05-31") in federal_holidays(2027)
    assert d("2027-01-18") in federal_holidays(2027)
    assert d("2027-02-15") in federal_holidays(2027)
    assert d("2027-09-06") in federal_holidays(2027)
    # Jan 1 2028 is a Saturday, observed Fri Dec 31 2027
    assert d("2027-12-31") in federal_holidays(2027)


def test_day_after_thanksgiving_is_business_day():
    assert is_business_day(d("2026-11-27"))


def test_bad_unit():
    with pytest.raises(ValueError):
        compute(d("2026-11-02"), 5, "days")
