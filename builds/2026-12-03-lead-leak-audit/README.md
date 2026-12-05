# Lead Leak Audit

Takes one month of a (synthetic) home-services company's call-tracking export and lists every job request that was missed and never reached within 24 hours, with spam, vendors and admin calls filtered out.

![demo](assets/demo.gif)

The model only labels voicemails. Plain code finds missed calls, after-hours calls and callbacks, and does all the counting. Unclear voicemails are listed for a person and never counted as leads.

![architecture](assets/architecture.png)

> All 25 sample months are synthetic: invented companies and voicemails, phone numbers in the fictional 555-01xx range.

## Requirements

- Python 3.10+
- An OpenAI API key, only for live labelling and the eval. The 25 sample months open with saved labels and no key.

## Setup and run

```bash
git clone <this repo> && cd weekend-builds/builds/2026-12-03-lead-leak-audit
cp .env.example .env        # add OPENAI_API_KEY (see the comment in the file)
./run.sh                    # creates .venv, installs, starts the app at http://localhost:8501
```

Other commands:

```bash
./run.sh test                         # 9 tests, no key needed
./run.sh eval                         # 25 months x 3 runs, writes eval/report.md (needs a key, about $0.40)
python cli.py log-09 --saved          # CLI, no key
python cli.py export.csv --close-rate 0.5 --ticket 450   # your own export (needs a key)
```

Export columns: `call_id, start_time (local, ISO), caller, direction (in/out), status (answered/missed/voicemail), duration_s, source, note`.

## Expected output

Pick `log-09` and press **Run audit**:

```
6 job requests missed and never reached within 24 h
Lost leads, after hours: 3     Not leads (spam, vendors, admin): 6     $ at risk: add inputs
```

The dollar figure stays hidden until you enter a close rate and an average ticket. Nothing is assumed.

## Rules

1. Missed = inbound call with status missed or voicemail.
2. Reached = an answered call with the same number (either direction) within 24 h of the missed call. An unanswered callback does not count; it is shown as "tried, not reached".
3. After hours = outside the business hours in `data/hours.json`.
4. Lost lead = labelled job_request AND not reached.
5. No voicemail = not counted. Unclear voicemail, or a call the model skipped = "needs a human", not counted.

## Eval

25 synthetic months, 277 labelled missed calls, 82 lost leads, 44 hand-written boundary notes (vendors selling "leads", listing scams, a permit office, past customers asking for new work). Labels frozen by hash before the first model call. Full results: [eval/report.md](eval/report.md).

| 3 runs, gpt-6.2-sol | Result |
|---|---|
| Months with the lost-lead list exactly right | 20, 21, 21 of 25 |
| Spam, vendor or admin call counted as a lost lead | 0 in all 75 month-runs |
| Every call labelled (no skipped ids) | 75 of 75 |
| Voicemails labelled as I labelled them | 738 of 753 |

All 15 label errors are one note, which appears in 5 months: "Calling back about the estimate Mike gave us last week for the new system, we have a question about the financing paperwork you sent." I labelled it a job request (an open quote is an unsold job). The model called it an existing-job question 7 times (the lead is hidden) and unclear 8 times (sent to a person). It is a judgment call, and it is my label.

## Cost and speed

About $0.005 per month of calls (75 eval calls cost $0.36), about 6 seconds each (p95 7.7 s). Every call is logged to `logs/usage.csv`. Prices from the provider's pricing page on 2026-12-03; re-check them.

## Known limits

- 25 months written by one person who also wrote the labels. This shows the design works on those cases, not on real exports.
- Real call-tracking exports differ (columns, transcripts vs. summaries, blocked numbers). You may need to map columns.
- No timezone or daylight-saving handling: times are taken as local.
- Voicemail transcripts are assumed. Calls with no voicemail are never counted, so real leakage is likely higher than reported.

## Layout

```
lead_leak/    rules.py (all counting), classify.py (the model call), pipeline.py, report.py
app.py cli.py Streamlit UI and CLI
data/         logs/ (25 synthetic months), hours.json, saved/ (stored labels for the no-key demo)
eval/         test cases, labels hash, runner, report
scripts/      make_logs.py (regenerates the data and labels), record_demo.py
tests/        hand-computed rule tests + a check that code and labels agree on all 25 months
```

## License

MIT, see [LICENSE](LICENSE).
