"""Generic markdown report generator for shared/eval results."""
from collections import defaultdict

from .runner import CaseResult


def _percentile(values: list[float], pct: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    idx = min(len(ordered) - 1, max(0, round(pct / 100 * (len(ordered) - 1))))
    return ordered[idx]


def generate_markdown_report(
    results: list[CaseResult],
    title: str = "Eval Report",
    highlight_categories: list[str] | None = None,
    notes: str | None = None,
) -> str:
    total = len(results)
    passed = sum(1 for r in results if r.passed)
    failed = total - passed
    pass_rate = (passed / total * 100) if total else 0.0
    avg_latency = (sum(r.latency_s for r in results) / total) if total else 0.0

    by_category: dict[str, list[CaseResult]] = defaultdict(list)
    for r in results:
        by_category[r.category].append(r)

    lines = [f"# {title}", ""]
    latencies = [r.latency_s for r in results]
    lines.append(f"**{passed}/{total} passed ({pass_rate:.0f}%)** — latency per case: "
                 f"avg {avg_latency:.2f}s, p50 {_percentile(latencies, 50):.2f}s, "
                 f"p95 {_percentile(latencies, 95):.2f}s")
    lines.append("")

    lines.append("## By category")
    lines.append("")
    lines.append("| Category | Passed | Total | Pass rate |")
    lines.append("|---|---|---|---|")
    for cat, cat_results in sorted(by_category.items()):
        cat_passed = sum(1 for r in cat_results if r.passed)
        cat_total = len(cat_results)
        lines.append(f"| {cat} | {cat_passed} | {cat_total} | {cat_passed / cat_total * 100:.0f}% |")
    lines.append("")

    scorer_stats: dict[str, list[bool]] = defaultdict(list)
    for r in results:
        for sc in r.scores:
            if sc.get("skipped"):
                continue
            scorer_stats[sc["name"]].append(bool(sc["passed"]))
    if scorer_stats:
        lines.append("## By scorer")
        lines.append("")
        lines.append("| Scorer | Passed | Total | Pass rate |")
        lines.append("|---|---|---|---|")
        for name, vals in sorted(scorer_stats.items()):
            lines.append(f"| {name} | {sum(vals)} | {len(vals)} | {sum(vals) / len(vals) * 100:.0f}% |")
        item_stats: dict[str, list[int]] = defaultdict(lambda: [0, 0])
        for r in results:
            for sc in r.scores:
                c = sc.get("counts")
                if c and not sc.get("skipped"):
                    item_stats[sc["name"]][0] += c["passed"]
                    item_stats[sc["name"]][1] += c["total"]
        if item_stats:
            lines.append("")
            lines.append("Item level (a scorer may report `counts: {passed, total}` for things inside one case, e.g. rows):")
            lines.append("")
            lines.append("| Scorer | Items passed | Items total |")
            lines.append("|---|---|---|")
            for name, (a, b) in sorted(item_stats.items()):
                lines.append(f"| {name} | {a} | {b} |")
        informational_names = sorted({sc["name"] for r in results for sc in r.scores
                                      if sc.get("required") is False and not sc.get("skipped")})
        if informational_names:
            lines.append("")
            lines.append("Informational (don't decide pass/fail): " + ", ".join(informational_names))
        lines.append("")

    usages = [r.prediction["usage"] for r in results
              if isinstance(r.prediction, dict) and isinstance(r.prediction.get("usage"), dict)]
    if usages:
        cost = sum(u.get("cost_usd", 0.0) for u in usages)
        tin = sum(u.get("input_tokens", 0) for u in usages)
        tout = sum(u.get("output_tokens", 0) for u in usages)
        lines.append("## Usage")
        lines.append("")
        lines.append(f"- total cost: ${cost:.4f} (${cost / len(usages):.4f} per case)")
        lines.append(f"- tokens: {tin:,} in / {tout:,} out")
        lines.append("")

    must_flag = [r for r in results if r.case.get("must_flag")]
    if must_flag:
        mf_passed = sum(1 for r in must_flag if r.passed)
        lines.append("## Must-flag cases")
        lines.append("")
        lines.append("Cases where a wrong automatic answer would cost the business money "
                     "(`must_flag: true`). `severity` is the case author's 1-5 judgement, not a measured cost.")
        lines.append("")
        lines.append(f"**{mf_passed}/{len(must_flag)} handled correctly.**")
        lines.append("")
        lines.append("| ID | Severity | Result | What went wrong |")
        lines.append("|---|---|---|---|")
        for r in sorted(must_flag, key=lambda r: -(r.case.get("severity") or 0)):
            detail = "; ".join(s_["detail"] for s_ in r.scores
                               if not s_["passed"] and s_.get("required", True)) or (r.error or "")
            lines.append(f"| {r.id} | {r.case.get('severity', '-')} | "
                         f"{'PASS' if r.passed else '**FAIL**'} | {detail} |")
        lines.append("")
        failed_mf = [r for r in must_flag if not r.passed]
        if failed_mf:
            worst = max(failed_mf, key=lambda r: r.case.get("severity") or 0)
            lines.append(f"**Costliest mistake (by severity): {worst.id}** — {worst.case.get('description', '')}")
        else:
            lines.append("**No must-flag case failed.**")
        lines.append("")

    if highlight_categories:
        highlighted = [r for r in results if r.category in highlight_categories]
        if highlighted:
            lines.append("## Escalation-critical cases")
            lines.append("")
            lines.append("These are cases where a wrong automatic answer would cost the business money.")
            lines.append("")
            lines.append("| ID | Category | Passed | Detail |")
            lines.append("|---|---|---|---|")
            for r in highlighted:
                detail = "; ".join(s["detail"] for s in r.scores if not s["passed"]) or (r.error or "ok")
                status = "PASS" if r.passed else "**FAIL**"
                lines.append(f"| {r.id} | {r.category} | {status} | {detail} |")
            lines.append("")

    if failed:
        lines.append("## Failures")
        lines.append("")
        for r in results:
            if r.passed:
                continue
            lines.append(f"### {r.id} ({r.category})")
            if r.error:
                lines.append(f"- error: `{r.error}`")
            for s in r.scores:
                if not s["passed"] and not s.get("skipped"):
                    tag = "" if s.get("required", True) else " (informational)"
                    lines.append(f"- {s['name']}{tag}: {s['detail']}")
            lines.append("")

    if notes:
        lines.append("## Notes")
        lines.append("")
        lines.append(notes)
        lines.append("")

    return "\n".join(lines)
