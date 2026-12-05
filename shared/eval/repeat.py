"""Aggregate several runs of the same eval. Task-agnostic.

    runs = [run(cases, predict, scorers) for _ in range(3)]
    md = generate_repeat_report(runs, title="My eval")
"""
from collections import defaultdict

from .runner import CaseResult


def case_consistency(runs: list[list[CaseResult]]) -> dict[str, dict]:
    """id -> {passes, n, category, must_flag, severity, details: [distinct failing details]}"""
    out: dict[str, dict] = {}
    for run in runs:
        for r in run:
            e = out.setdefault(r.id, {"passes": 0, "n": 0, "category": r.category,
                                      "must_flag": bool(r.case.get("must_flag")),
                                      "severity": r.case.get("severity"),
                                      "description": r.case.get("description", ""), "details": []})
            e["n"] += 1
            e["passes"] += int(r.passed)
            if not r.passed:
                for s in r.scores:
                    if not s["passed"] and s.get("required", True):
                        d = f"{s['name']}: {s['detail']}"
                        if d not in e["details"]:
                            e["details"].append(d)
                if r.error and r.error not in e["details"]:
                    e["details"].append(r.error)
    return out


def generate_repeat_report(runs: list[list[CaseResult]], title: str = "Repeated eval") -> str:
    n = len(runs)
    cons = case_consistency(runs)
    total = len(cons)
    per_run = [sum(1 for r in run if r.passed) for run in runs]
    always = [i for i, c in cons.items() if c["passes"] == c["n"]]
    never = [i for i, c in cons.items() if c["passes"] == 0]
    some = [i for i, c in cons.items() if 0 < c["passes"] < c["n"]]

    L = [f"# {title}", "", f"{n} runs over {total} cases.", "",
         "Fully correct per run: " + ", ".join(f"run {i + 1}: {p}/{total}" for i, p in enumerate(per_run)), "",
         f"- passed in every run: {len(always)}/{total}",
         f"- failed in every run: {len(never)}/{total}",
         f"- failed in some runs only: {len(some)}/{total}", ""]

    def table(ids, heading):
        if not ids:
            return
        L.extend([f"## {heading}", "", "| Case | Category | Must-flag | Passed | What failed |", "|---|---|---|---|---|"])
        for i in ids:
            c = cons[i]
            L.append(f"| {i} | {c['category']} | {'yes' if c['must_flag'] else ''} | {c['passes']}/{c['n']} | "
                     f"{'; '.join(c['details'])[:300]} |")
        L.append("")

    table(never, "Failed in every run")
    table(some, "Failed in some runs only (flaky)")

    # scorer-level, aggregated over every run
    by_scorer: dict[str, list[int]] = defaultdict(lambda: [0, 0])
    items: dict[str, list[int]] = defaultdict(lambda: [0, 0])
    for run in runs:
        for r in run:
            for s in r.scores:
                if s.get("skipped"):
                    continue
                by_scorer[s["name"]][0] += int(s["passed"])
                by_scorer[s["name"]][1] += 1
                if s.get("counts"):
                    items[s["name"]][0] += s["counts"]["passed"]
                    items[s["name"]][1] += s["counts"]["total"]
    L.extend(["## Per-check scores (all runs pooled)", "", "| Check | Cases passed | Item level |", "|---|---|---|"])
    for name in sorted(by_scorer):
        a, b = by_scorer[name]
        it = f"{items[name][0]}/{items[name][1]}" if name in items else ""
        L.append(f"| {name} | {a}/{b} | {it} |")
    L.append("")

    mf = [i for i, c in cons.items() if c["must_flag"]]
    if mf:
        L.extend(["## Must-flag cases", "", "| Case | Severity | Passed | What failed |", "|---|---|---|---|"])
        for i in sorted(mf, key=lambda i: -(cons[i]["severity"] or 0)):
            c = cons[i]
            L.append(f"| {i} | {c['severity']} | {c['passes']}/{c['n']} | {'; '.join(c['details'])[:300]} |")
        bad = [i for i in mf if cons[i]["passes"] < cons[i]["n"]]
        if bad:
            worst = max(bad, key=lambda i: (cons[i]["severity"] or 0, cons[i]["n"] - cons[i]["passes"]))
            L.extend(["", f"Costliest mistake (highest severity, then most failing runs): **{worst}**, "
                          f"{cons[worst]['description']}", ""])
        else:
            L.extend(["", "No must-flag case failed in any run.", ""])

    cost = sum((r.prediction["usage"].get("cost_usd", 0.0) for run in runs for r in run
                if isinstance(r.prediction, dict) and isinstance(r.prediction.get("usage"), dict)))
    calls = sum(1 for run in runs for r in run if isinstance(r.prediction, dict) and r.prediction.get("usage"))
    lat = sorted(r.latency_s for run in runs for r in run)
    if calls:
        L.extend(["## Cost and latency", "", f"- {calls} calls, ${cost:.4f} total, ${cost / calls:.4f} per call",
                  f"- latency per call: p50 {lat[len(lat) // 2]:.1f}s, p95 {lat[min(len(lat) - 1, int(len(lat) * 0.95))]:.1f}s, "
                  f"max {lat[-1]:.1f}s", ""])
    return "\n".join(L)
