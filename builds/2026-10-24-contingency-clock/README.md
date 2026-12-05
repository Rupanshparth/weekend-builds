# Contingency Clock

Reads a (synthetic) residential purchase agreement PDF, lists every contingency deadline with the clause it came from, holds back anything ambiguous for a human, and writes a calendar file from only the rows a person approves.

![demo](assets/demo.gif)

The model only **reads** (clause text, number, unit, anchor, page). Plain code does **all** date math under one documented rule set. Anything it can't count without guessing is flagged, never guessed.

![architecture](assets/architecture.png)

> All 30 sample contracts are synthetic: invented parties, addresses and brokerage, original agreement wording (no state association form text). Output must be confirmed by the agent or transaction coordinator against the signed contract. Not legal advice.

## Requirements

- Python 3.10+
- An OpenAI API key, only for live reads and the eval. The 30 sample contracts open with saved results and no key.
- Optional, to regenerate the samples or re-record the demo: `pip install -r requirements-extras.txt`

## Setup and run

```bash
git clone <this repo> && cd weekend-builds/builds/2026-10-24-contingency-clock
cp .env.example .env        # add OPENAI_API_KEY (see the comment in the file)
./run.sh                    # creates .venv, installs, starts the app at http://localhost:8501
```

Other commands:

```bash
./run.sh test               # 30 unit tests, no key needed
./run.sh eval               # 30 contracts x 3 runs, writes eval/report.md (needs a key, about $1.80)
python cli.py cc-03 --saved --approve inspection,financing --ics out.ics   # CLI, no key
```

## Expected output

Pick `cc-03` and press **Read contract**. Acceptance is Mon Nov 16, 2026 and the inspection clause says ten business days:

```
READY   Inspection contingency   2026-12-01 17:00  p.2
        Business day 10 after acceptance. Skipped: Sat Nov 21, Sun Nov 22, Thu Nov 26 (Thanksgiving Day),
        Sat Nov 28, Sun Nov 29. A plain 10-day count would give Thu Nov 26.
```

Pick `cc-16` (inspection says only "ten (10) days"): that row shows **Needs a human. No date was guessed.** and cannot be approved until you type a date.

## Counting rules (v1.0, also shown in the app)

1. Day 0 is the Date of Acceptance. Day 1 is the next calendar day.
2. Calendar days unless the clause says business days. Plain "days" is flagged.
3. Business day = not Saturday, Sunday or a US federal holiday (weekend holidays are observed on Friday or Monday).
4. A calendar-day deadline landing on a non-business day rolls forward to the next business day.
5. Deadline time is 5:00 PM local unless the clause states a time.
6. A date written out in the clause is used as written.
7. Only acceptance-based and written-date deadlines are supported. Other anchors ("after Buyer receives...") are flagged.

Flagged, never guessed: missing, unreadable or altered acceptance date; no calendar/business unit; body vs addendum conflict; digits that disagree with words; handwritten edits; unsupported anchor; a quote not found in the PDF's text layer.

## Eval

30 synthetic contracts (3 layouts: single column, dense two-column with addendum, scanned image-only), 85 expected deadline rows, 14 cases where a wrong automatic date would cost money. Labels were hand-computed and frozen by hash (`eval/LABELS.sha256`) before the first model call. Full results: [eval/report.md](eval/report.md).

| 3 runs, gpt-6-sol | Result |
|---|---|
| Contracts fully correct | 29 of 30 in every run |
| Dates exact (ready rows) | 192 of 192 |
| Ambiguous rows held for a human | 63 of 63 |
| Wrong date marked ready | 0 of 192 |
| Clauses quoted correctly | 252 of 255 |

The one failing contract (`cc-27`) fails the same way every run: with a handwritten date written over a printed one, the model's quote blends both. The row was still held for a human.

## Cost and speed

About $0.02 per contract (90 eval calls cost $1.79), about 8 seconds each (6 s for text PDFs, 12 s for scans). Every call is logged to `logs/usage.csv` (tokens, cost, latency). Prices were copied from the provider's pricing page on 2026-10-24; re-check them.

## Known limits

- 30 contracts written by one person who also wrote the checks. This shows the design works on those cases, not how it behaves on real paper.
- One rule set. Real contracts and states differ (day counting, local holidays, times of day).
- The quote check against the PDF text layer cannot run on scanned PDFs.
- Scan quality here is simulated. No photos, folded pages, stamps or real handwriting.
- Time is "local" (floating) in the .ics. No time zone handling.

## Layout

```
contingency_clock/   rules.py (all date math), pipeline.py (flags), extract.py (the model call), ics.py
app.py  cli.py       Streamlit UI and CLI
data/contracts/      30 synthetic PDFs     data/saved/  saved model output for each
eval/                labels, runner, report  (uses ../../shared/eval)
scripts/             make_contracts.py (regenerates the PDFs and labels), record_demo.py
tests/               30 tests, hand-computed dates
```

## License

MIT, see [LICENSE](LICENSE).
