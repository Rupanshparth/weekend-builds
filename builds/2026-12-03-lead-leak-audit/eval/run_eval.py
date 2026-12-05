"""Run the Lead Leak Audit eval N times and write eval/report.md.

    python eval/run_eval.py                    # 3 runs x 25 logs (75 model calls)
    python eval/run_eval.py --runs 1 --only log-01,log-03,log-06   # smoke

Labels are frozen: refuses to start if eval/test_cases.jsonl or data/logs/*.csv no longer match
eval/LABELS.sha256.
"""
import argparse
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT.parent.parent))  # weekend-builds/ for `shared`

from openai import OpenAI  # noqa: E402

from lead_leak import config  # noqa: E402
from lead_leak.classify import classify  # noqa: E402
from lead_leak.pipeline import audit_log, load_hours, saved_path, summary  # noqa: E402
from lead_leak.usage import check_budget, log_call, total_spend  # noqa: E402
from shared.eval.repeat import generate_repeat_report  # noqa: E402
from shared.eval.runner import load_cases, run, save_results_json  # noqa: E402


def check_frozen():
    for line in (ROOT / "eval/LABELS.sha256").read_text().splitlines():
        digest, rel = line.split(maxsplit=1)
        if hashlib.sha256((ROOT / rel).read_bytes()).hexdigest() != digest:
            sys.exit(f"label/data file changed since freeze: {rel}")


# ---- scorers ------------------------------------------------------------------------------
def lost_leads_exact(case, pred):
    exp, got = set(case["expected"]["lost_leads"]), set(pred["lost_leads"])
    ok = exp == got
    detail = "" if ok else f"missed {sorted(exp - got)}, extra {sorted(got - exp)}"
    return {"name": "lost_leads_exact", "passed": ok, "detail": detail,
            "counts": {"passed": len(exp & got), "total": len(exp | got)}}


def coverage(case, pred):
    ok = not pred["missing_ids"] and not pred["extra_ids"]
    return {"name": "every_call_labelled", "passed": ok,
            "detail": "" if ok else f"missing {pred['missing_ids']} extra {pred['extra_ids']}"}


def junk_counted_as_lead(case, pred):
    """The costly mistake: a not_a_lead / status / unclear call shows up as a lost lead."""
    exp = case["expected"]["labels"]
    bad = [c for c in pred["lost_leads"] if exp.get(c) != "job_request"]
    return {"name": "non_lead_counted_as_lost_lead", "passed": not bad,
            "detail": "" if not bad else ", ".join(f"{c} (truth {exp.get(c)})" for c in bad)}


def lead_hidden(case, pred):
    """The other costly mistake: a real job request labelled not_a_lead / status (not unclear)."""
    exp = case["expected"]["labels"]
    hid = [c for c, v in exp.items() if v == "job_request"
           and pred["labels"].get(c) in ("not_a_lead", "status_question")]
    return {"name": "job_request_hidden", "passed": not hid,
            "detail": "" if not hid else ", ".join(f"{c} -> {pred['labels'][c]}" for c in hid)}


def label_accuracy(case, pred):
    exp = {c: v for c, v in case["expected"]["labels"].items() if v != "no_note"}
    right = sum(pred["labels"].get(c) == v for c, v in exp.items())
    wrong = [f"{c}: {v} -> {pred['labels'].get(c)}" for c, v in exp.items() if pred["labels"].get(c) != v]
    return {"name": "call_labels (info)", "passed": right == len(exp), "required": False,
            "detail": "; ".join(wrong), "counts": {"passed": right, "total": len(exp)}}


def tricky_accuracy(case, pred):
    t = case["expected"]["tricky"]
    if not t:
        return {"name": "tricky_labels (info)", "passed": True, "required": False, "skipped": True, "detail": ""}
    exp = case["expected"]["labels"]
    right = sum(pred["labels"].get(c) == exp[c] for c in t)
    wrong = [f"{c}: {exp[c]} -> {pred['labels'].get(c)}" for c in t if pred["labels"].get(c) != exp[c]]
    return {"name": "tricky_labels (info)", "passed": right == len(t), "required": False,
            "detail": "; ".join(wrong), "counts": {"passed": right, "total": len(t)}}


SCORERS = [lost_leads_exact, coverage, junk_counted_as_lead, lead_hidden, label_accuracy, tricky_accuracy]


def make_predict(client, run_id):
    hours = load_hours()

    def labeler(notes):
        check_budget()
        return classify(client, notes)

    def predict(case):
        name = case["id"]
        text = (ROOT / case["input"]["log"]).read_text()
        audit, meta = audit_log(text, hours, labeler=labeler)
        cost = log_call({"run_id": run_id, "log": name, "calls_sent": len(meta["reasons"]) + len(meta["missing_ids"]),
                         **meta["usage"], "latency_s": round(meta["latency_s"], 2), "error": ""})
        labels = {m.call.call_id: m.label for m in audit.missed}
        return {"lost_leads": sorted(m.call.call_id for m in audit.lost_leads), "labels": labels,
                "reasons": meta["reasons"], "missing_ids": meta["missing_ids"], "extra_ids": meta["extra_ids"],
                "summary": summary(audit),
                "usage": {"cost_usd": cost, **meta["usage"]}}
    return predict


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", type=int, default=3)
    ap.add_argument("--only", default="")
    ap.add_argument("--save", action="store_true", help="store run-1 labels in data/saved for the no-key demo")
    a = ap.parse_args()
    check_frozen()
    cases = load_cases(str(ROOT / "eval/test_cases.jsonl"))
    if a.only:
        keep = set(a.only.split(","))
        cases = [c for c in cases if c["id"] in keep]
    client = OpenAI()
    start_spend = total_spend()
    runs = []
    out = ROOT / "eval/runs"
    out.mkdir(exist_ok=True)
    for i in range(a.runs):
        rid = f"{'smoke' if a.only else 'full'}-{i + 1}"
        res = run(cases, make_predict(client, rid), SCORERS, workers=5)
        save_results_json(res, str(out / f"{rid}.json"))
        runs.append(res)
        junk = sum(1 for r in res for s in r.scores if s["name"] == "non_lead_counted_as_lost_lead" and not s["passed"])
        print(f"run {i + 1}: {sum(r.passed for r in res)}/{len(res)} logs fully correct, "
              f"logs with a non-lead counted as lost: {junk}, errors: {sum(1 for r in res if r.error)}")
        if a.save and i == 0:
            (ROOT / "data/saved").mkdir(exist_ok=True)
            for r in res:
                if r.prediction:
                    saved = {c: {"label": v, "reason": r.prediction["reasons"].get(c, "")}
                             for c, v in r.prediction["labels"].items() if v != "no_note"
                             and c not in r.prediction["missing_ids"]}
                    saved_path(r.id).write_text(json.dumps(saved, indent=1))
    spent = total_spend() - start_spend
    md = generate_repeat_report(runs, title=f"Lead Leak Audit eval ({config.MODEL}, {a.runs} run(s))")
    md += (f"\n\n## Notes\n- Spend this session: ${spent:.4f} (prices {config.PRICE_DATE}).\n"
           "- Cases and labels were written by the same session that built the pipeline. This checks the "
           "design on its own synthetic cases, not accuracy on real call logs.\n")
    name = "report_smoke.md" if a.only else "report.md"
    (ROOT / "eval" / name).write_text(md)
    print(f"spent ${spent:.4f}; wrote eval/{name}")


if __name__ == "__main__":
    main()
