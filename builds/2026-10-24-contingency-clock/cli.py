"""Command line version.

    python cli.py data/contracts/cc-03.pdf                      # live read, prints the table
    python cli.py cc-03 --saved                                  # no API call, uses data/saved/cc-03.json
    python cli.py cc-03 --saved --approve inspection,financing --ics out.ics
"""
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

from contingency_clock import rules  # noqa: E402
from contingency_clock.ics import build_ics  # noqa: E402


def main() -> None:
    ap = argparse.ArgumentParser(description="Extract contingency deadlines from a synthetic purchase agreement PDF.")
    ap.add_argument("pdf", help="path to a PDF, or a sample id like cc-03")
    ap.add_argument("--saved", action="store_true", help="use the saved result for a sample id instead of calling the model")
    ap.add_argument("--approve", default="", help="comma-separated row ids to approve (flagged rows cannot be approved here)")
    ap.add_argument("--ics", default="", help="write approved rows to this .ics file")
    a = ap.parse_args()

    if a.saved:
        res = json.loads((ROOT / "data" / "saved" / f"{Path(a.pdf).stem}.json").read_text())
    else:
        from contingency_clock.pipeline import analyze
        pdf = a.pdf if a.pdf.endswith(".pdf") else str(ROOT / "data" / "contracts" / f"{a.pdf}.pdf")
        res = analyze(pdf).to_dict()

    print(f"{res['doc']}  acceptance: {res['acceptance_date'] or 'NOT USABLE (' + res['acceptance_status'] + ')'}")
    for r in res["rows"]:
        if r["status"] == "ready":
            print(f"  READY   {r['label']:<28} {r['deadline_date']} {r['deadline_time']}  p.{r['page']}\n          {r['explanation']}")
        else:
            print(f"  HOLD    {r['label']:<28} needs a human: {', '.join(f['code'] for f in r['flags'])}  p.{r['page']}")
        print(f"          \"{r['quote'][:110]}\"")
    u = res.get("usage", {})
    print(f"\n{u.get('input_tokens', 0)} in / {u.get('output_tokens', 0)} out tokens, ${u.get('cost_usd', 0):.4f}, {res.get('latency_s', 0):.1f}s")
    print(rules.DISCLAIMER)

    if a.ics:
        want = {x for x in a.approve.split(",") if x}
        ok = [r for r in res["rows"] if r["id"] in want and r["status"] == "ready"]
        skipped = want - {r["id"] for r in ok}
        if skipped:
            print(f"Not approved (unknown or needs a human): {sorted(skipped)}")
        Path(a.ics).write_text(build_ics(ok, res["doc"]))
        print(f"wrote {a.ics} with {len(ok)} approved rows")


if __name__ == "__main__":
    main()
