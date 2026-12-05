import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from nameplate.decode import decode, quote  # noqa: E402


def test_labels_decode_consistently():
    for line in open(ROOT / "eval/test_cases.jsonl"):
        e = json.loads(line)["expected"]
        tons, year, _ = decode(e["brand"], e["model"], e["serial"])
        assert (tons, year) == (e["tons"], e["year"]), e


def test_corvale_digits_are_not_size():
    assert decode("Corvale", "CVL16C", "C1903-1234")[0] == 2.5


def test_larkfield_week_first():
    assert decode("Larkfield", "LKF-H36", "0918L123456")[1] == 2018


def test_misread_brand_fails_format():
    assert decode("Bellhaven Air", "NWC-4A036-1", "B2017123456")[0] is None


def test_lookalike_chars_rejected():
    assert decode("Northwind Comfort", "NWC-4AO36-1", "NW1612345678")[0] is None
    assert decode("Bellhaven Air", "BH0B6R", "B2017123456")[0] is None


def test_invalid_btu_rejected():
    assert decode("Bellhaven Air", "BH037R", "B2017123456")[0] is None


def test_bad_week_rejected():
    assert decode("Northwind Comfort", "NWC-4A036-1", "NW1699123456")[1] is None


def test_no_quote_without_size():
    assert quote(None, "R-410A", 2015)[0] is None
    assert quote(3.0, "R-22", 2009)[0] == "B"


def test_real_families_match_labels():
    import csv
    from nameplate.decode import decode_real
    for r in csv.DictReader(open(ROOT / "eval/real_sources.csv")):
        tons, _ = decode_real(r["model"])
        assert tons == (float(r["tons"]) if r["tons"] else None), r["id"]


def test_real_unknown_family_not_guessed():
    from nameplate.decode import decode_real
    assert decode_real("GSXN403610")[0] is None   # Goodman not in the supported list -> look up
