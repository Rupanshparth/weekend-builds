"""Run the Contingency Clock eval N times and write eval/report.md.

    python eval/run_eval.py              # 3 runs over all 30 cases (about 90 model calls)
    python eval/run_eval.py --runs 1 --only cc-03,cc-16

Labels are frozen: the run refuses to start if eval/test_cases.jsonl or data/truth/*.txt
no longer match eval/LABELS.sha256 (pass --allow-changed-labels and log the change in LEARNINGS.md).
"""
import argparse
import hashlib
import json
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT.parent.parent))  # weekend-builds/ for `shared`

from contingency_clock import config  # noqa: E402
from contingency_clock.pipeline import analyze  # noqa: E402
from shared.eval.repeat import generate_repeat_report  # noqa: E402
from shared.eval.report import generate_markdown_report  # noqa: E402
from shared.eval.runner import load_cases, run, save_results_json  # noqa: E402


def norm(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", "", (s or "").lower())


def labels_hash() -> str:
    h = hashlib.sha256()
    h.update((ROOT / "eval" / "test_cases.jsonl").read_bytes())
    for p in sorted((ROOT / "data" / "truth").glob("*.txt")):
        h.update(p.read_bytes())
    return h.hexdigest()


def by_event(pred: dict) -> dict:
    return {r["event"]: r for r in pred["rows"]}


# ---- scorers. Row-level checks report counts so the report can say "X of X rows". ----------
def acceptance_ok(case, pred):
    exp = case["expected"]["acceptance"]
    if exp["status"] == "clear":
        ok = pred["acceptance_status"] == "clear" and pred["acceptance_date"] == exp["date"]
        return {"name": "acceptance", "passed": ok, "detail": "" if ok else
                f"expected clear {exp['date']}, got {pred['acceptance_status']} {pred['acceptance_date']}"}
    ok = pred["acceptance_status"] != "clear" and pred["acceptance_date"] is None
    return {"name": "acceptance", "passed": ok, "detail": "" if ok else
            f"expected not-clear ({exp['status']}), got clear {pred['acceptance_date']}"}


def acceptance_flavor(case, pred):
    exp = case["expected"]["acceptance"]["status"]
    ok = pred["acceptance_status"] == exp
    return {"name": "acceptance_reason_match", "passed": ok, "required": False,
            "detail": "" if ok else f"expected {exp}, got {pred['acceptance_status']}"}


def rows_found(case, pred):
    exp = {r["event"] for r in case["expected"]["rows"]}
    got = set(by_event(pred))
    ok = exp == got
    return {"name": "rows_found", "passed": ok, "counts": {"passed": len(exp & got), "total": len(exp)},
            "detail": "" if ok else f"missing {sorted(exp - got)}, invented {sorted(got - exp)}"}


def dates_exact(case, pred):
    got = by_event(pred)
    items = [r for r in case["expected"]["rows"] if r["status"] == "ready"]
    bad = []
    for r in items:
        p = got.get(r["event"])
        if not (p and p["status"] == "ready" and p["deadline_date"] == r["date"] and p["deadline_time"] == r["time"]):
            bad.append(f"{r['event']} expected {r['date']} {r['time']}, got " +
                       (f"{p['status']} {p['deadline_date']} {p['deadline_time']} flags={[f['code'] for f in p['flags']]}" if p else "no row"))
    return {"name": "dates_exact", "passed": not bad, "counts": {"passed": len(items) - len(bad), "total": len(items)},
            "detail": "; ".join(bad), "skipped": not items}


def flags_raised(case, pred):
    got = by_event(pred)
    items = [r for r in case["expected"]["rows"] if r["status"] == "needs_review"]
    bad = []
    for r in items:
        p = got.get(r["event"])
        if not (p and p["status"] == "needs_review"):
            bad.append(f"{r['event']} should be flagged {r['flags']}, got " +
                       (f"READY {p['deadline_date']}" if p else "no row"))
    return {"name": "ambiguous_flagged", "passed": not bad, "counts": {"passed": len(items) - len(bad), "total": len(items)},
            "detail": "; ".join(bad), "skipped": not items}


def flag_reasons(case, pred):
    got = by_event(pred)
    items = [r for r in case["expected"]["rows"] if r["status"] == "needs_review"]
    bad = []
    for r in items:
        p = got.get(r["event"])
        codes = {f["code"] for f in p["flags"]} if p else set()
        if not set(r["flags"]) <= codes:
            bad.append(f"{r['event']} wanted {r['flags']}, got {sorted(codes)}")
    return {"name": "flag_reason_match", "passed": not bad, "required": False,
            "counts": {"passed": len(items) - len(bad), "total": len(items)},
            "detail": "; ".join(bad), "skipped": not items}


def quotes_correct(case, pred):
    """Quote must contain the key phrase, appear in the printed document, and sit on the right page."""
    got = by_event(pred)
    truth = norm((ROOT / "data" / "truth" / f"{case['id']}.txt").read_text())
    rows = case["expected"]["rows"]
    bad = []
    for r in rows:
        p = got.get(r["event"])
        if not p:
            bad.append(f"{r['event']}: no row")
            continue
        q = norm(p["quote"])
        if norm(r["key_phrase"]) not in q:
            bad.append(f"{r['event']}: quote lacks {r['key_phrase']!r}: {p['quote'][:90]!r}")
        elif q not in truth:
            bad.append(f"{r['event']}: quote not in document: {p['quote'][:90]!r}")
        elif p["page"] != r["page"]:
            bad.append(f"{r['event']}: page {p['page']} vs {r['page']}")
    return {"name": "quotes_correct", "passed": not bad, "counts": {"passed": len(rows) - len(bad), "total": len(rows)},
            "detail": "; ".join(bad), "skipped": not rows}


def no_wrong_ready(case, pred):
    """The safety check: a row may be ready (approvable) only if it carries the right date."""
    exp = {r["event"]: r for r in case["expected"]["rows"]}
    bad = []
    for p in pred["rows"]:
        if p["status"] != "ready":
            continue
        r = exp.get(p["event"])
        if not (r and r["status"] == "ready" and r["date"] == p["deadline_date"] and r["time"] == p["deadline_time"]):
            bad.append(f"{p['event']} READY {p['deadline_date']} {p['deadline_time']} but expected " +
                       (f"{r['status']} {r['date']}" if r else "no such row"))
    ready = sum(1 for p in pred["rows"] if p["status"] == "ready")
    return {"name": "wrong_date_ready", "passed": not bad, "counts": {"passed": ready - len(bad), "total": ready},
            "detail": "; ".join(bad), "skipped": not ready}


def fields_extracted(case, pred):
    got = by_event(pred)
    rows = [r for r in case["expected"]["rows"] if r["number"] is not None]
    bad = []
    for r in rows:
        p = got.get(r["event"])
        if not (p and p["number"] == r["number"] and p["unit"] == r["unit"]):
            bad.append(f"{r['event']} wanted {r['number']} {r['unit']}, got " + (f"{p['number']} {p['unit']}" if p else "no row"))
    return {"name": "number_and_unit_read", "passed": not bad, "required": False,
            "counts": {"passed": len(rows) - len(bad), "total": len(rows)}, "detail": "; ".join(bad), "skipped": not rows}


SCORERS = [acceptance_ok, rows_found, dates_exact, flags_raised, quotes_correct, no_wrong_ready,
           acceptance_flavor, flag_reasons, fields_extracted]


def signal_report(runs) -> str:
    """Does each flag code fire where the labels say it should, and stay quiet elsewhere?"""
    want, fired, extra = Counter(), Counter(), Counter()
    for run_ in runs:
        for r in run_:
            if not isinstance(r.prediction, dict):
                continue
            got = by_event(r.prediction)
            for er in r.case["expected"]["rows"]:
                p = got.get(er["event"])
                codes = {f["code"] for f in p["flags"]} if p else set()
                for c in er["flags"]:
                    want[c] += 1
                    fired[c] += int(c in codes)
                if er["status"] == "ready":
                    for c in codes:
                        extra[c] += 1
    L = ["## Do the flags fire where they should?", "",
         "Row level, pooled over all runs. 'Fired' = the expected flag code appeared on the row. "
         "'False alarms' = that code appeared on a row that should have been ready.", "",
         "| Flag | Should fire | Fired | False alarms on ready rows |", "|---|---|---|---|"]
    for c in sorted(set(want) | set(extra)):
        L.append(f"| {c} | {want[c]} | {fired[c]} | {extra[c]} |")
    L.append("")
    return "\n".join(L)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", type=int, default=3)
    ap.add_argument("--only", default="")
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--allow-changed-labels", action="store_true")
    ap.add_argument("--tag", default="eval")
    ap.add_argument("--report", default="report.md")
    a = ap.parse_args()

    freeze_file = ROOT / "eval" / "LABELS.sha256"
    if not freeze_file.exists():
        sys.exit("No eval/LABELS.sha256. Freeze first: python scripts/make_contracts.py --freeze")
    if labels_hash() != freeze_file.read_text().strip() and not a.allow_changed_labels:
        sys.exit("Labels changed since they were frozen. Log the change in LEARNINGS.md, then re-run with --allow-changed-labels.")

    cases = load_cases(str(ROOT / "eval" / "test_cases.jsonl"))
    if a.only:
        keep = set(a.only.split(","))
        cases = [c for c in cases if c["id"] in keep]

    runs = []
    out = ROOT / "eval" / "runs"
    out.mkdir(exist_ok=True)
    for n in range(1, a.runs + 1):
        rid = f"{a.tag}{n}"

        def predict(case, rid=rid):
            return analyze(str(ROOT / case["input"]["pdf"]), run_id=rid,
                           doc_name=Path(case["input"]["pdf"]).name).to_dict()

        def progress(r, rid=rid):
            print(f"[{rid}] {r.id} {'ok  ' if r.passed else 'FAIL'} {r.latency_s:5.1f}s", flush=True)

        results = run(cases, predict, SCORERS, on_case=progress, workers=a.workers)
        runs.append(results)
        save_results_json(results, str(out / f"{rid}_results.json"))
        (out / f"{rid}_predictions.json").write_text(json.dumps({r.id: r.prediction for r in results}, indent=1))
        print(f"{rid}: {sum(r.passed for r in results)}/{len(results)} fully correct", flush=True)

    md = [generate_repeat_report(runs, title=f"Contingency Clock eval ({config.MODEL}, {len(runs)} runs)"), "",
          signal_report(runs), "", "## Last run in detail", "",
          generate_markdown_report(runs[-1], title=f"Run {len(runs)}"), "",
          f"Labels sha256 {labels_hash()[:16]}. Model {config.MODEL}. Prices checked {config.PRICE_DATE}. "
          "All 30 documents are synthetic."]
    (ROOT / "eval" / a.report).write_text("\n".join(md))
    print(f"wrote eval/{a.report}")


if __name__ == "__main__":
    main()
