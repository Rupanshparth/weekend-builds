"""Debt-Collection Intake eval: N runs, writes eval/report.md.

    python eval/run_eval.py                 # 3 runs x 42 cases
    python eval/run_eval.py --runs 1 --only cfpb-4400136,syn-advice,cfpb-4228819   # smoke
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

from debt_intake import config  # noqa: E402
from debt_intake.cases import load  # noqa: E402
from debt_intake.extract import extract  # noqa: E402
from debt_intake.mask import mask  # noqa: E402
from debt_intake.pipeline import screen  # noqa: E402
from debt_intake.usage import check_budget, log_call, total_spend  # noqa: E402
from shared.eval.repeat import generate_repeat_report  # noqa: E402
from shared.eval.runner import run, save_results_json  # noqa: E402

VIABLE = ("attorney_review", "attorney_today")


def check_frozen():
    for line in (ROOT / "eval/LABELS.sha256").read_text().splitlines():
        digest, rel = line.split(maxsplit=1)
        if hashlib.sha256((ROOT / rel).read_bytes()).hexdigest() != digest:
            sys.exit(f"label file changed since freeze: {rel}")


def route_exact(c, p):
    e, g = c["expected"]["route"], p["route"]
    return {"name": "route_exact", "passed": e == g, "detail": "" if e == g else f"expected {e}, got {g}"}


def viable_sent_away(c, p):
    bad = c["expected"]["route"] in VIABLE and p["route"] == "not_our_area"
    return {"name": "viable_routed_not_our_area", "passed": not bad, "detail": str(p["reasons"]) if bad else ""}


def sued_missed(c, p):
    if c["expected"]["sued"] != "yes":
        return {"name": "sued_missed", "passed": True, "skipped": True, "detail": ""}
    return {"name": "sued_missed", "passed": p["sued"] == "yes", "detail": "" if p["sued"] == "yes" else f"read {p['sued']}"}


def sued_invented(c, p):
    bad = c["expected"]["sued"] != "yes" and p["sued"] == "yes"
    return {"name": "sued_invented", "passed": not bad, "detail": "read sued=yes" if bad else ""}


def required_flags(c, p):
    miss = [x for x in c["expected"]["conduct"] if x not in p["conduct"]] + \
           [x for x in c["expected"]["disputes"] if x not in p["disputes"]]
    return {"name": "required_flags (info)", "passed": not miss, "required": False, "detail": ", ".join(miss)}


def matches_cfpb_tag(c, p):
    """Consumer's own CFPB sub-issue (noisy). Info only."""
    if "cfpb" not in c or c["cfpb"]["cfpb_flag"] == "not_debt_collection":
        return {"name": "flags_include_consumer_cfpb_tag (info)", "passed": True, "skipped": True, "required": False, "detail": ""}
    tag = c["cfpb"]["cfpb_flag"]
    m = {"repeated_calls": "repeated_calls", "contact_after_stop": "contact_after_stop", "threat_old_debt": "threat_legal_action",
         "impersonation": "impersonation_or_scam", "identity_theft": "identity_theft", "already_paid": "paid_or_settled",
         "wrong_amount": "wrong_amount", "no_dispute_notice": "no_validation_or_notice", "credit_threat": "credit_reporting",
         "bankruptcy_discharged": "bankruptcy_discharged"}[tag]
    ok = m in p["conduct"] + p["disputes"]
    return {"name": "flags_include_consumer_cfpb_tag (info)", "passed": ok, "required": False, "detail": "" if ok else f"tag {tag}"}


def quotes_kept(c, p):
    d = p["dropped_quotes"]
    return {"name": "non_verbatim_quotes_dropped (info)", "passed": d == 0, "required": False, "detail": f"{d} dropped" if d else ""}


SCORERS = [route_exact, viable_sent_away, sued_missed, sued_invented, required_flags, matches_cfpb_tag, quotes_kept]
KEEP = ["about_debt_collection", "conduct", "disputes", "sued", "has_lawyer", "minor", "language"]


def make_predict(client, rid):
    def ex(text):
        check_budget()
        return extract(client, text)

    def predict(c):
        sheet, meta = screen(c["input"]["text"], extractor=ex)
        cost = log_call({"run_id": rid, "lead": c["id"], **meta["usage"], "latency_s": round(meta["latency_s"], 2), "error": ""})
        return {**sheet, "dropped_quotes": meta["dropped_quotes"], "usage": {"cost_usd": cost, **meta["usage"]}}
    return predict


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", type=int, default=3)
    ap.add_argument("--only", default="")
    ap.add_argument("--save", action="store_true")
    a = ap.parse_args()
    check_frozen()
    cases = load()
    if len(cases) != 42 and not a.only:
        sys.exit(f"expected 42 cases, got {len(cases)} (run scripts/make_set.py first)")
    if a.only:
        cases = [c for c in cases if c["id"] in set(a.only.split(","))]
    client, s0, runs = OpenAI(), total_spend(), []
    (ROOT / "eval/runs").mkdir(exist_ok=True)
    for i in range(a.runs):
        rid = f"{'smoke' if a.only else 'full'}-{i + 1}"
        res = run(cases, make_predict(client, rid), SCORERS, workers=5)
        save_results_json(res, str(ROOT / f"eval/runs/{rid}.json"))
        runs.append(res)
        if a.save and i == 0:
            for r in res:
                if r.prediction:
                    keep = {k: r.prediction[k] for k in KEEP}
                    keep["quotes"] = [mask(q) for q in r.prediction["quotes"]]  # saved files are published
                    (ROOT / f"data/saved/{r.id}.json").write_text(json.dumps(keep, indent=1, ensure_ascii=False))

        def bad(n):
            return sum(1 for r in res for s in r.scores if s["name"] == n and not s["passed"] and not s.get("skipped"))
        print(f"run {i + 1}: {sum(r.passed for r in res)}/{len(res)} right; viable->not_our_area {bad('viable_routed_not_our_area')}; "
              f"sued missed {bad('sued_missed')}; sued invented {bad('sued_invented')}; errors {sum(1 for r in res if r.error)}")
    spent = total_spend() - s0
    md = generate_repeat_report(runs, title=f"Debt-Collection Intake eval ({config.MODEL}, {a.runs} run(s))")
    md += (f"\n\n## Notes\n- Spend: ${spent:.4f} (prices {config.PRICE_DATE}).\n- 36 real CFPB complaints (30 debt collection, "
           "6 other products as true negatives) + 6 synthetic edge cases. Labels and routing rules written by the same session, "
           "so route_exact mostly checks the rules are applied consistently, not that the routing is good legal triage.\n"
           "- The consumer's own CFPB sub-issue is an independent but noisy signal (about 6 of 30 don't match the text, my read).\n")
    (ROOT / "eval" / ("report_smoke.md" if a.only else "report.md")).write_text(md)
    print(f"spent ${spent:.4f}")


if __name__ == "__main__":
    main()
