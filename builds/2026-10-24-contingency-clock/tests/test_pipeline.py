"""No network. Fake model output in, rows out."""
import json
from datetime import date
from pathlib import Path

import pytest

from contingency_clock import rules
from contingency_clock.models import Clause, Extraction
from contingency_clock.pipeline import build_rows, words_to_int

ROOT = Path(__file__).resolve().parent.parent


def clause(event="inspection", digits=10, words="ten", unit="calendar", anchor="acceptance", source="body",
           written_date=None, hand=False, quote="Buyer may inspect within ten (10) calendar days.", page=2, time=None):
    return Clause(event=event, source=source, page=page, quote=quote, number_digits=digits, number_words=words,
                  unit=unit, anchor=anchor, written_date=written_date, stated_time=time, handwritten_edit=hand)


def ext(*clauses, acc="2026-11-02", status="clear", altered=False):
    return Extraction(acceptance_date=acc, acceptance_status=status, acceptance_quote=None, acceptance_page=3,
                      acceptance_altered=altered, clauses=list(clauses))


def only_row(e):
    _, _, rows = build_rows(e)
    assert len(rows) == 1
    return rows[0]


def codes(row):
    return [f["code"] for f in row.flags]


def test_clean_row_is_ready_with_date_and_reason():
    r = only_row(ext(clause()))
    assert r.status == "ready" and r.deadline_date == "2026-11-12" and r.deadline_time == "17:00"
    assert r.explanation


def test_unit_unspecified_never_gets_a_date():
    r = only_row(ext(clause(unit="unspecified")))
    assert r.status == "needs_review" and codes(r) == ["UNIT_UNSPECIFIED"] and r.deadline_date is None


@pytest.mark.parametrize("status,code", [("blank", "NO_ACCEPTANCE_DATE"), ("illegible", "ACCEPTANCE_UNREADABLE")])
def test_acceptance_problems_flag_relative_rows(status, code):
    r = only_row(ext(clause(), acc=None, status=status))
    assert codes(r) == [code] and r.deadline_date is None


def test_altered_acceptance_flags():
    r = only_row(ext(clause(), altered=True))
    assert codes(r) == ["ACCEPTANCE_ALTERED"]


def test_written_date_row_needs_no_acceptance():
    r = only_row(ext(clause("closing", None, None, "not_applicable", "written_date", written_date="2026-12-18"),
                     acc=None, status="blank"))
    assert r.status == "ready" and r.deadline_date == "2026-12-18"


def test_stated_time_used():
    r = only_row(ext(clause("inspection", None, None, "not_applicable", "written_date", written_date="2026-11-13", time="18:00")))
    assert r.deadline_time == "18:00"


def test_conflict_between_body_and_addendum():
    _, _, rows = build_rows(ext(clause(), clause(digits=7, words="seven", source="addendum")))
    assert len(rows) == 1 and "CONFLICT" in codes(rows[0]) and rows[0].deadline_date is None and rows[0].alt_quotes


def test_identical_restatement_is_not_a_conflict():
    _, _, rows = build_rows(ext(clause(), clause(source="addendum")))
    assert rows[0].status == "ready"


def test_digits_vs_words_mismatch():
    r = only_row(ext(clause(digits=12, words="ten")))
    assert "NUMBER_MISMATCH" in codes(r)


def test_handwritten_and_other_anchor():
    assert "HANDWRITTEN" in codes(only_row(ext(clause(hand=True))))
    assert "UNSUPPORTED_ANCHOR" in codes(only_row(ext(clause("disclosure_review", anchor="other_event"))))


def test_quote_must_be_in_text_layer_when_present():
    e = ext(clause(quote="Made up sentence."))
    _, _, rows = build_rows(e, page_texts=["Buyer may inspect within ten (10) calendar days."])
    assert "QUOTE_NOT_VERIFIED" in codes(rows[0])
    _, _, rows = build_rows(ext(clause()), page_texts=["Buyer may inspect within ten (10) calendar days."])
    assert rows[0].status == "ready" and rows[0].verified_in_text_layer


def test_words_to_int():
    assert words_to_int("twenty-one") == 21 and words_to_int("ten") == 10 and words_to_int("banana") is None


def test_hand_labels_agree_with_date_engine():
    """Every relative 'ready' label (worked out by hand) must equal what rules.compute gives."""
    n = 0
    for line in open(ROOT / "eval" / "test_cases.jsonl"):
        c = json.loads(line)
        acc = c["expected"]["acceptance"]["date"]
        for r in c["expected"]["rows"]:
            if r["status"] == "ready" and r["number"] is not None:
                got = rules.compute(date.fromisoformat(acc), r["number"], r["unit"]).deadline.isoformat()
                assert got == r["date"], (c["id"], r["event"], got, r["date"])
                n += 1
    assert n >= 40
