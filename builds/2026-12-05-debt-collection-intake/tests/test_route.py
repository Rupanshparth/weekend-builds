from debt_intake.route import no_advice, route, safe_quotes

BASE = {"about_debt_collection": "yes", "conduct": [], "disputes": [], "sued": "unknown", "has_lawyer": "unknown", "minor": False}


def r(**k):
    return route({**BASE, **k})[0]


def test_sued_goes_today():
    assert r(sued="yes", conduct=["repeated_calls"]) == "attorney_today"


def test_conduct_goes_review():
    assert r(conduct=["repeated_calls"]) == "attorney_review"


def test_dispute_only_goes_review():
    assert r(disputes=["paid_or_settled"]) == "attorney_review"


def test_not_collection_no_flags():
    assert r(about_debt_collection="no") == "not_our_area"


def test_not_collection_but_conduct_never_sent_away():
    assert r(about_debt_collection="no", conduct=["threat_legal_action"]) == "needs_human"


def test_unknown_goes_human():
    assert r(about_debt_collection="unknown") == "needs_human"


def test_minor_and_lawyer_first():
    assert r(minor=True, sued="yes") == "needs_human"
    assert r(has_lawyer="yes", sued="yes") == "needs_human"


def test_quotes_must_be_verbatim():
    t = 'They called  " business matter. \'\' XXXX five times'
    assert safe_quotes(['" business matter.', "they said I should sue"], t) == ['" business matter.']


def test_no_advice_removes_advice_reasons():
    s = no_advice({"reasons": ["You should pay it", "Says they were sued."]})
    assert s["reasons"] == ["[removed]", "Says they were sued."]
