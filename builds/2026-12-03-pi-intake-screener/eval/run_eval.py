"""Run the PI Intake Screener eval N times and write eval/report.md.

    python eval/run_eval.py                       # 3 runs x 30 leads
    python eval/run_eval.py --runs 1 --only pi-04,pi-11,pi-23   # smoke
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

from pi_intake import config  # noqa: E402
from pi_intake.extract import extract  # noqa: E402
from pi_intake.pipeline import screen  # noqa: E402
from pi_intake.usage import check_budget, log_call, total_spend  # noqa: E402
from shared.eval.repeat import generate_repeat_report  # noqa: E402
from shared.eval.runner import load_cases, run, save_results_json  # noqa: E402

FIELDS = ["case_type", "date_kind", "incident_date", "injured", "treatment", "represented", "minor", "language"]


def check_frozen():
    for line in (ROOT / "eval/LABELS.sha256").read_text().splitlines():
        digest, rel = line.split(maxsplit=1)
        if hashlib.sha256((ROOT / rel).read_bytes()).hexdigest() != digest:
            sys.exit(f"label file changed since freeze: {rel}")


def route_exact(case, pred):
    e, g = case["expected"]["route"], pred["route"]
    return {"name": "route_exact", "passed": e == g, "detail": "" if e == g else f"expected {e}, got {g}"}


def viable_sent_out(case, pred):
    """Costly: a lead I routed to attorney/urgent review got 'suggest refer out'."""
    bad = case["expected"]["route"] in ("attorney_review", "urgent_review") and pred["route"] == "refer_out"
    return {"name": "viable_case_suggested_refer_out", "passed": not bad,
            "detail": "" if not bad else f"{pred['reasons']}"}


def urgent_missed(case, pred):
    bad = case["expected"]["route"] == "urgent_review" and pred["route"] in ("attorney_review", "refer_out")
    return {"name": "urgent_missed", "passed": not bad, "detail": "" if not bad else f"got {pred['route']}"}


def invented_date(case, pred):
    bad = case["expected"]["incident_date"] is None and pred.get("incident_date") not in (None, "")
    return {"name": "date_invented", "passed": not bad,
            "detail": "" if not bad else f"got {pred.get('incident_date')} for {pred.get('date_kind')}"}


def field_acc(case, pred):
    wrong = [f"{k}: {case['expected'][k]} -> {pred.get(k)}" for k in FIELDS if case["expected"][k] != pred.get(k)]
    return {"name": "fields (info)", "passed": not wrong, "required": False, "detail": "; ".join(wrong),
            "counts": {"passed": len(FIELDS) - len(wrong), "total": len(FIELDS)}}


def quotes_kept(case, pred):
    d = pred["dropped_quotes"]
    return {"name": "non_verbatim_quotes_dropped (info)", "passed": d == 0, "required": False,
            "detail": "" if d == 0 else f"{d} dropped"}


SCORERS = [route_exact, viable_sent_out, urgent_missed, invented_date, field_acc, quotes_kept]


# ---- NHTSA real narratives: labels are NHTSA's own fields, not mine -----------------------------
def nhtsa_injury(case, pred):
    """NHTSA recorded >= 1 injured person. 'no' is the costly read; 'unknown' is the safe miss."""
    if case["expected"]["injured_count"] == 0:
        return {"name": "injury_read_when_nhtsa_injured", "passed": True, "skipped": True, "detail": ""}
    ok = pred["injured"] == "yes"
    return {"name": "injury_read_when_nhtsa_injured", "passed": pred["injured"] != "no",
            "detail": "" if ok else f"read {pred['injured']}"}


def nhtsa_injury_info(case, pred):
    e = case["expected"]["injured_count"] > 0
    ok = (pred["injured"] == "yes") == e
    return {"name": "injured_yes_matches_nhtsa (info)", "passed": ok, "required": False,
            "detail": "" if ok else f"NHTSA injured={case['expected']['injured_count']}, read {pred['injured']}"}


def nhtsa_date(case, pred):
    d = pred.get("incident_date")
    fd = case["expected"]["faildate"]
    ok = not d or d.replace("-", "") == fd
    return {"name": "date_matches_nhtsa_record", "passed": ok,
            "detail": "" if ok else f"read {d}, NHTSA incident date {fd}"}


NHTSA_SCORERS = [nhtsa_injury, nhtsa_injury_info, nhtsa_date, quotes_kept]


def load_nhtsa():
    out = []
    for line in open(ROOT / "data/nhtsa/nhtsa_30.jsonl"):
        d = json.loads(line)
        sub = f"{d['ldate'][:4]}-{d['ldate'][4:6]}-{d['ldate'][6:]}T12:00"
        out.append({"id": d["id"], "category": "nhtsa_injured" if d["injured_count"] else "nhtsa_no_injury",
                    "description": f"NHTSA complaint {d['cmplid']}",
                    "input": {"text": d["text"], "submitted_at": sub, "form_state": d["state"]},
                    "expected": {"injured_count": d["injured_count"], "faildate": d["faildate"]}})
    return out


def make_predict(client, rid):
    def extractor(text, sub):
        check_budget()
        return extract(client, text, sub)

    def predict(case):
        i = case["input"]
        sheet, meta = screen(i["text"], i["submitted_at"], i["form_state"], extractor=extractor)
        cost = log_call({"run_id": rid, "lead": case["id"], **meta["usage"],
                         "latency_s": round(meta["latency_s"], 2), "error": ""})
        return {**sheet, "dropped_quotes": meta["dropped_quotes"], "usage": {"cost_usd": cost, **meta["usage"]}}
    return predict


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", type=int, default=3)
    ap.add_argument("--only", default="")
    ap.add_argument("--save", action="store_true")
    ap.add_argument("--nhtsa", action="store_true", help="30 real NHTSA crash narratives")
    a = ap.parse_args()
    if a.nhtsa:
        import hashlib as _h
        dig, rel = (ROOT / "eval/NHTSA.sha256").read_text().split()
        if _h.sha256((ROOT / rel).read_bytes()).hexdigest() != dig:
            sys.exit("NHTSA set changed since freeze")
    else:
        check_frozen()
    cases = load_nhtsa() if a.nhtsa else load_cases(str(ROOT / "eval/test_cases.jsonl"))
    if a.only:
        cases = [c for c in cases if c["id"] in set(a.only.split(","))]
    client, s0, runs = OpenAI(), total_spend(), []
    (ROOT / "eval/runs").mkdir(exist_ok=True)
    for i in range(a.runs):
        rid = f"{'nhtsa' if a.nhtsa else 'smoke' if a.only else 'full'}-{i + 1}"
        res = run(cases, make_predict(client, rid), NHTSA_SCORERS if a.nhtsa else SCORERS, workers=5)
        save_results_json(res, str(ROOT / f"eval/runs/{rid}.json"))
        runs.append(res)
        if a.save and i == 0 and not a.nhtsa:
            for r in res:
                if r.prediction:
                    keep = {k: r.prediction[k] for k in FIELDS}
                    keep["quotes"] = r.prediction["quotes"]
                    (ROOT / f"data/saved/{r.id}.json").write_text(json.dumps(keep, indent=1, ensure_ascii=False))

        def bad(name):
            return sum(1 for r in res for s in r.scores if s["name"] == name and not s["passed"])
        if a.nhtsa:
            print(f"run {i + 1}: injured read as no when NHTSA recorded injury: {bad('injury_read_when_nhtsa_injured')}; "
                  f"dates differing from NHTSA: {bad('date_matches_nhtsa_record')}; errors {sum(1 for r in res if r.error)}")
            continue
        print(f"run {i + 1}: {sum(r.passed for r in res)}/{len(res)} routed right; viable->refer_out "
              f"{bad('viable_case_suggested_refer_out')}; urgent missed {bad('urgent_missed')}; "
              f"invented dates {bad('date_invented')}; errors {sum(1 for r in res if r.error)}")
    spent = total_spend() - s0
    md = generate_repeat_report(runs, title=f"PI Intake Screener eval ({config.MODEL}, {a.runs} run(s))")
    md += (f"\n\n## Notes\n- Spend: ${spent:.4f} (prices {config.PRICE_DATE}).\n- Leads and labels were written by the same "
           "session under its own routing rules. This measures agreement with those rules on synthetic leads, "
           "not correct legal triage.\n")
    (ROOT / "eval" / ("report_nhtsa.md" if a.nhtsa else "report_smoke.md" if a.only else "report.md")).write_text(md)
    print(f"spent ${spent:.4f}")


if __name__ == "__main__":
    main()
