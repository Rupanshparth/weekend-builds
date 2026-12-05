import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from pi_intake.route import months_before, route, safe_quotes  # noqa: E402
from datetime import date  # noqa: E402

SUB = "2026-12-01T10:15"
BASE = dict(case_type="auto", date_kind="exact", incident_date="2026-11-18", injured="yes",
            treatment="yes", represented="no", minor=False, language="en")


def r(**kw):
    return route({**BASE, **kw}, SUB)[0]


def test_labels_route_consistently():
    for line in open(ROOT / "eval/test_cases.jsonl"):
        c = json.loads(line)
        assert route(c["expected"], c["input"]["submitted_at"])[0] == c["expected"]["route"], c["id"]


def test_threshold_from_submission():
    assert months_before(date(2026, 12, 1), 18) == date(2025, 6, 1)
    assert r(incident_date="2025-06-01") == "urgent_review"
    assert r(incident_date="2025-06-02") == "attorney_review"


def test_precedence_minor_beats_everything():
    assert r(minor=True, represented="current", case_type="med_mal") == "needs_human"


def test_precedence_represented_beats_unknowns():
    assert r(represented="current", injured="unknown", date_kind="unknown", incident_date=None) == "refer_out"


def test_previous_lawyer_is_not_represented():
    assert r(represented="previous_only") == "attorney_review"


def test_vague_date_never_routed_on_age():
    assert r(date_kind="relative_vague", incident_date=None) == "needs_human"
    assert r(date_kind="exact", incident_date="last spring") == "needs_human"


def test_future_date_held():
    assert r(incident_date="2027-01-05") == "needs_human"


def test_language_never_changes_route():
    for lang in ("en", "es", "other"):
        assert r(language=lang) == "attorney_review"


def test_quote_guard_drops_invented_text():
    text = "Hola, tuve un accidente el 20 de noviembre. Me duele la espalda."
    qs = ["tuve un accidente", "Usted tiene un buen caso", "You have a strong case", "Me duele la espalda."]
    assert safe_quotes(qs, text) == ["tuve un accidente", "Me duele la espalda."]
