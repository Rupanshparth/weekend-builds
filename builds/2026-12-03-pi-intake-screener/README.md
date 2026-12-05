# PI Intake Screener

Reads a (synthetic) personal-injury web lead and gives intake staff a fact sheet and a suggested route: attorney review today, attorney review, needs a person, or suggest refer out.

![demo](assets/demo.gif)

The model only fills in facts and points to exact quotes from the message. It writes no sentences of its own, so it cannot give advice. Plain code applies the firm's routing rules. Anything unclear goes to a person. Nothing is declined automatically and nothing is sent to the lead.

![architecture](assets/architecture.png)

> All 30 leads are synthetic and hand-written for an invented firm. **Not legal advice.** The 18-month line is the firm's own triage threshold, not a filing deadline.

## Requirements

- Python 3.10+
- An OpenAI API key, only for live screening and the eval. The 30 sample leads open with saved results and no key.

## Setup and run

```bash
git clone <this repo> && cd weekend-builds/builds/2026-12-03-pi-intake-screener
cp .env.example .env        # add OPENAI_API_KEY (see the comment in the file)
./run.sh                    # creates .venv, installs, starts the app at http://localhost:8501
```

Other commands:

```bash
./run.sh test                     # 9 tests, no key needed
./run.sh eval                     # 30 leads x 3 runs, writes eval/report.md (needs a key, about $0.25)
python cli.py pi-21 --saved       # CLI, no key
python cli.py --text "Rear ended on Nov 18 2026, neck pain, saw a doctor."   # live (needs a key)
```

## Expected output

`python cli.py pi-21 --saved` (slipped on ice Jan 15 2025, asks if a $2,000 offer is fair):

```
ATTORNEY REVIEW TODAY (OLDER INCIDENT)
  Lawyer not mentioned: ask whether they have one.
  Incident 2025-01-15 is 18+ months before submission (firm triage threshold, not a filing deadline).
```

The lead's question about the offer is not answered. The tool has no way to write an answer.

## Routing rules (first match wins)

1. Injured person may be under 18 -> needs a person.
2. Has a lawyer now -> suggest refer out. (A lawyer who dropped them, or a free consult, is not "now".)
3. Case type not taken (workplace-only injuries, medical care) -> suggest refer out.
4. No injury -> suggest refer out.
5. Case type, injury or date unclear (vague dates like "last spring" or month-only) -> needs a person.
6. Exact incident date 18+ months before submission -> attorney review today.
7. Otherwise -> attorney review. If no lawyer was mentioned, the reason says to ask.

Case types taken and the threshold are in `pi_intake/config.py`.

## Eval

30 hand-written leads, 17 must-flag (relative dates, a dropped lawyer vs a current one, "I was fine" then therapy, parents writing for children, a Spanish lead, an on-the-job crash caused by another driver, a lead asking if an offer is fair). Full results: [eval/report.md](eval/report.md).

| 3 runs, gpt-6.2-sol | Result |
|---|---|
| Routed as I routed them | 28 of 30 in every run |
| Viable case suggested for refer-out | 0 of 90 |
| Older case missed for urgent review | 0 of 90 |
| Incident date made up | 0 of 90 |
| Quote not found in the message | 0 |

Both misses went to "needs a person": "in the hospital still" and "my car was hit while parked, nobody was in it" were not read as injured yes/no. One label change was made after the first smoke test (lawyer status "not mentioned"), logged in LEARNINGS.md with before/after.

### Real data: 30 NHTSA crash complaints

Public-domain vehicle complaints from NHTSA (15 where the filer reported an injury, 15 crashes with none), run through the same extraction, 3 runs. Rebuild the set with `python scripts/make_nhtsa_set.py`. Full results: [eval/report_nhtsa.md](eval/report_nhtsa.md).

| 3 runs, real complaints | Result |
|---|---|
| Injury complaint read as "not injured" | 0 of 45 reads |
| Injury complaint read as injured "yes" | 10 of 15, every run |
| Injury complaint read as "unknown" (goes to a person) | 5 of 15, every run |
| No-injury crash read as injured "yes" | 0 of 15, every run |

Of the 5 "unknown": 3 never mention an injury in the text (only NHTSA's checkbox does), 1 mentions only airbags, and 1 is a real miss: "my Wife was treated at ECMC hospital for 12 days". It went to a person, not to "not injured". These are vehicle complaints, not law-firm leads, so this tests reading real messy writing, not routing.

## Cost and speed

About $0.0024 per lead (90 eval calls cost $0.22), 3 seconds (p95 3.8 s). Every call is logged to `logs/usage.csv`. Prices from the provider's pricing page on 2026-12-03.

## Known limits

- 30 leads and the labels were written by one person. This measures agreement with my own rules, not correct legal triage.
- The routing rules belong to an invented firm. A real firm sets its own.
- No deadline or statute logic. The urgency line is a choice, not law.
- Web text only: no calls, no attachments.

## Layout

```
pi_intake/    extract.py (the model call), route.py (rules + quote guard), pipeline.py
app.py cli.py Streamlit inbox and CLI
data/saved/   stored extraction for each sample lead
eval/         test cases (written by scripts/make_cases.py), labels hash, runner, report
tests/        routing rules, threshold, precedence, language, quote guard
```

## License

MIT, see [LICENSE](LICENSE).
