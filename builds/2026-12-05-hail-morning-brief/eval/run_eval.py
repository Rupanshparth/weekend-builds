"""Hail Morning Brief eval: 40 real SPC comments x N runs -> eval/report.md.

    python eval/run_eval.py                 # 3 runs
    python eval/run_eval.py --runs 1 --only spc-250525-4,spc-250417-46,spc-250423-5   # smoke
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

from hail import config  # noqa: E402
from hail.extract import extract  # noqa: E402
from hail.usage import check_budget, log_call, total_spend  # noqa: E402
from shared.eval.repeat import generate_repeat_report  # noqa: E402
from shared.eval.runner import load_cases, run, save_results_json  # noqa: E402

KEEP = ["source", "damage", "mostly_smaller", "is_correction"]


def check_frozen():
    for line in (ROOT / "eval/LABELS.sha256").read_text().splitlines():
        digest, rel = line.split(maxsplit=1)
        if hashlib.sha256((ROOT / rel).read_bytes()).hexdigest() != digest:
            sys.exit(f"label file changed since freeze: {rel}")


def all_fields(c, p):
    e = c["expected"]
    wrong = [f"{k}: {e[k]} -> {p[k]}" for k in KEEP if (sorted(e[k]) != sorted(p[k]) if k == "damage" else e[k] != p[k])]
    return {"name": "all_fields_right", "passed": not wrong, "detail": "; ".join(wrong)}


def damage_invented(c, p):
    bad = not c["expected"]["damage"] and bool(p["damage"])
    return {"name": "damage_invented", "passed": not bad, "detail": str(p["damage"]) if bad else ""}


def damage_missed(c, p):
    if not c["expected"]["damage"]:
        return {"name": "damage_missed", "passed": True, "skipped": True, "detail": ""}
    return {"name": "damage_missed", "passed": bool(p["damage"]), "detail": "" if p["damage"] else "no damage read"}


def false_confirm(c, p):
    """Costly: a report that isn't from a trained/official source read as one (would confirm a county alone)."""
    bad = c["expected"]["source"] != "trained_or_official" and p["source"] == "trained_or_official"
    return {"name": "wrongly_read_as_trained", "passed": not bad, "detail": f"{c['expected']['source']} -> trained" if bad else ""}


def field(name):
    def f(c, p):
        e, g = c["expected"][name], p[name]
        ok = sorted(e) == sorted(g) if name == "damage" else e == g
        return {"name": f"{name} (info)", "passed": ok, "required": False, "detail": "" if ok else f"{e} -> {g}"}
    return f


SCORERS = [all_fields, damage_invented, damage_missed, false_confirm] + [field(k) for k in KEEP]


def make_predict(client, rid):
    def predict(c):
        check_budget()
        read, usage, lat = extract(client, c["input"]["comment"])
        cost = log_call({"run_id": rid, "lead": c["id"], **usage, "latency_s": round(lat, 2), "error": ""})
        return {**read.model_dump(), "usage": {"cost_usd": cost, **usage}}
    return predict


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", type=int, default=3)
    ap.add_argument("--only", default="")
    ap.add_argument("--save", action="store_true")
    a = ap.parse_args()
    check_frozen()
    cases = load_cases(str(ROOT / "eval/test_cases.jsonl"))
    if a.only:
        cases = [c for c in cases if c["id"] in set(a.only.split(","))]
    client, s0, runs = OpenAI(), total_spend(), []
    (ROOT / "eval/runs").mkdir(exist_ok=True)
    for i in range(a.runs):
        rid = f"{'smoke' if a.only else 'full'}-{i + 1}"
        res = run(cases, make_predict(client, rid), SCORERS, workers=5)
        save_results_json(res, str(ROOT / f"eval/runs/{rid}.json"))
        runs.append(res)

        def bad(n):
            return sum(1 for r in res for s in r.scores if s["name"] == n and not s["passed"] and not s.get("skipped"))
        print(f"run {i + 1}: {sum(r.passed for r in res)}/{len(res)} all right; damage invented {bad('damage_invented')}; "
              f"damage missed {bad('damage_missed')}; wrongly trained {bad('wrongly_read_as_trained')}; errors {sum(1 for r in res if r.error)}")
    spent = total_spend() - s0
    md = generate_repeat_report(runs, title=f"Hail Morning Brief eval ({config.MODEL}, {a.runs} run(s))")
    md += (f"\n\n## Notes\n- Spend: ${spent:.4f} (prices {config.PRICE_DATE}).\n- 40 real NOAA SPC hail report comments "
           "(April-May 2025), sampled by what the comment says. Labels written by the same session; this checks reading "
           "the comments, not whether a county actually had roof damage.\n")
    (ROOT / "eval" / ("report_smoke.md" if a.only else "report.md")).write_text(md)
    print(f"spent ${spent:.4f}")


if __name__ == "__main__":
    main()
