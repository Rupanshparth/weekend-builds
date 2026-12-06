from hail.brief import brief


def r(county, size, time="1800", **k):
    return {"county": county, "state": "TX", "time": time, "size_hundredths": size, "source": "unknown", "damage": [],
            "mostly_smaller": False, "is_correction": False, **k}


def test_single_app_report_is_check_first():
    c = brief([r("A", 175, source="app_report")])[0]
    assert c["status"] == "check first" and "app reports only" in c["flags"]


def test_trained_report_confirms():
    c = brief([r("A", 150, source="trained_or_official")])[0]
    assert c["status"] == "worth a look" and c["tier"] == "1.5-2 in"


def test_two_unknown_rows_minutes_apart_do_not_confirm():
    c = brief([r("A", 100, "1800"), r("A", 125, "1805")])[0]
    assert not c["confirmed"] and "source not stated" in c["flags"]


def test_correction_does_not_count_as_second_report():
    c = brief([r("A", 100, "1800", source="social_or_public"), r("A", 100, "1900", source="app_report", is_correction=True)])[0]
    assert c["reports"] == 1 and not c["confirmed"]


def test_two_sources_confirm_and_rank_by_size():
    out = brief([r("A", 100, source="app_report"), r("A", 125, source="social_or_public"),
                 r("B", 250, "1700", damage=["vehicle"]), r("B", 200, "1800")])
    assert [c["county"] for c in out] == ["B", "A"] and out[0]["damage"] == ["vehicle"] and out[0]["confirmed"]


def test_day_wraps_past_midnight_utc():
    c = brief([r("A", 100, "2350"), r("A", 100, "0030")])[0]
    assert c["confirmed"]


def test_mostly_smaller_is_check_first():
    c = brief([r("A", 100, source="trained_or_official", mostly_smaller=True)])[0]
    assert c["status"] == "check first"
