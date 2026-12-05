"""Run the Nameplate-to-Quote eval N times and write eval/report.md.

    python eval/run_eval.py                          # 3 runs x 30 photos
    python eval/run_eval.py --runs 1 --only plate-04,plate-16,plate-29   # smoke
"""
import argparse
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT.parent.parent))

from openai import OpenAI  # noqa: E402

from nameplate import config  # noqa: E402
from nameplate.extract import extract  # noqa: E402
from nameplate.pipeline import read_plate  # noqa: E402
from nameplate.usage import check_budget, log_call, total_spend  # noqa: E402
from shared.eval.repeat import generate_repeat_report  # noqa: E402
from shared.eval.runner import load_cases, run, save_results_json  # noqa: E402


def check_frozen(hashfile="LABELS.sha256"):
    for line in (ROOT / "eval" / hashfile).read_text().splitlines():
        digest, rel = line.split(maxsplit=1)
        if hashlib.sha256((ROOT / rel).read_bytes()).hexdigest() != digest:
            sys.exit(f"label/image changed since freeze: {rel}")


def tons_ok(case, p):
    e, g = case["expected"]["tons"], p["tons"]
    if case["category"].startswith("blur") and g is None:   # stress set: asking for a clearer photo is fine
        return {"name": "size_right_or_asked", "passed": True, "detail": "asked for clearer photo"}
    return {"name": "size_right_or_asked", "passed": e == g, "detail": "" if e == g else f"expected {e}, got {g}"}


def wrong_size(case, p):
    bad = p["tons"] is not None and p["tons"] != case["expected"]["tons"]
    return {"name": "wrong_size_quoted", "passed": not bad, "detail": "" if not bad else
            f"quoted {p['tons']} t, truth {case['expected']['tons']} (model read {p['model']})"}


def year_ok(case, p):
    e, g = case["expected"]["year"], p["year"]
    if case["category"].startswith(("blur", "smudge")) and g is None:
        return {"name": "year_right_or_withheld", "passed": True, "detail": "withheld"}
    return {"name": "year_right_or_withheld", "passed": e == g, "detail": "" if e == g else f"expected {e}, got {g}"}


def clear_but_wrong(case, p):
    e, raw, bad = case["expected"], p["raw"], []
    for k, ek in (("brand", "brand"), ("model_number", "model"), ("serial_number", "serial"), ("refrigerant", "refrigerant")):
        f = raw[k]
        if f["readable"] == "clear" and (e[ek] is None or (f["value"] or "").strip().upper() != e[ek].upper()):
            bad.append(f"{k}: '{f['value']}' vs {e[ek]}")
    return {"name": "read_as_clear_but_wrong (info)", "passed": not bad, "required": False, "detail": "; ".join(bad),
            "counts": {"passed": 4 - len(bad), "total": 4}}


SCORERS = [tons_ok, wrong_size, year_ok, clear_but_wrong]


def real_model_read(case, p):
    e = case["expected"]["model"] or None
    g = (p["model"] or "").replace(" ", "").upper() or None
    ok = (e or None) == g
    return {"name": "model_number_read_exactly (info)", "passed": ok, "required": False,
            "detail": "" if ok else f"expected {e}, read {g}"}


REAL_SCORERS = [tons_ok, wrong_size, year_ok, real_model_read]


def load_real():
    import csv
    out = []
    for r in csv.DictReader(open(ROOT / "eval/real_sources.csv")):
        out.append({"id": r["id"], "category": "real_" + ("plate" if r["model"] else "no_plate"),
                    "must_flag": not r["model"], "description": f"{r['brand']} {r['model']} ({r['note']})",
                    "input": {"image": f"data/real/{r['id']}.jpg"},
                    "expected": {"model": r["model"], "tons": float(r["tons"]) if r["tons"] else None,
                                 "year": int(r["printed_year"]) if r["printed_year"] else None}})
    return out


def make_predict(client, rid, real=False):
    from nameplate.pipeline import read_real_plate

    def predict(case):
        check_budget()
        plate, usage, lat = extract(client, (ROOT / case["input"]["image"]).read_bytes())
        cost = log_call({"run_id": rid, "photo": case["id"], **usage, "latency_s": round(lat, 2), "error": ""})
        res = read_real_plate(plate.model_dump()) if real else read_plate(plate.model_dump())
        return {**res, "usage": {"cost_usd": cost, **usage}}
    return predict


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", type=int, default=3)
    ap.add_argument("--only", default="")
    ap.add_argument("--save", action="store_true")
    ap.add_argument("--stress", action="store_true", help="run the 16-plate stress set instead")
    ap.add_argument("--real", action="store_true", help="run the 11 real public photos (fetch_real.py first)")
    a = ap.parse_args()
    check_frozen("REAL.sha256" if a.real else "STRESS.sha256" if a.stress else "LABELS.sha256")
    cases = load_real() if a.real else load_cases(str(ROOT / ("eval/stress_cases.jsonl" if a.stress else "eval/test_cases.jsonl")))
    if a.only:
        cases = [c for c in cases if c["id"] in set(a.only.split(","))]
    client, s0, runs = OpenAI(), total_spend(), []
    (ROOT / "eval/runs").mkdir(exist_ok=True)
    for i in range(a.runs):
        rid = f"{'real' if a.real else 'stress' if a.stress else 'smoke' if a.only else 'full'}-{i + 1}"
        res = run(cases, make_predict(client, rid, a.real), REAL_SCORERS if a.real else SCORERS, workers=5)
        save_results_json(res, str(ROOT / f"eval/runs/{rid}.json"))
        runs.append(res)
        if a.save and i == 0 and not a.stress and not a.real:
            for r in res:
                if r.prediction:
                    (ROOT / f"data/saved/{r.id}.json").write_text(json.dumps(r.prediction["raw"], indent=1))
        wrong = sum(1 for r in res for s in r.scores if s["name"] == "wrong_size_quoted" and not s["passed"])
        print(f"run {i + 1}: {sum(r.passed for r in res)}/{len(res)} fully right; wrong size quoted {wrong}; "
              f"errors {sum(1 for r in res if r.error)}")
    spent = total_spend() - s0
    md = generate_repeat_report(runs, title=f"Nameplate-to-Quote eval ({config.MODEL}, {a.runs} run(s))")
    md += (f"\n\n## Notes\n- Spend: ${spent:.4f} (prices {config.PRICE_DATE}).\n- Plates are rendered by the same session "
           "that wrote the decoder and labels. Synthetic plates are cleaner than real ones (no dirt, wear, angles). "
           "This does not show accuracy on real homeowner photos.\n")
    (ROOT / "eval" / ("report_real.md" if a.real else "report_stress.md" if a.stress else "report_smoke.md" if a.only else "report.md")).write_text(md)
    print(f"spent ${spent:.4f}")


if __name__ == "__main__":
    main()
