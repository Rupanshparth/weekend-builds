# Debt-Collection Intake Router

Reads a message from someone dealing with a debt collector and turns it into a fact sheet for a consumer-protection law firm: what the collector did, why the person says they don't owe it, whether they were sued, with exact quotes. Code routes it: attorney today, attorney review, needs a person, or not our area.

![demo](assets/demo.gif)

The model only fills in fields and points to quotes. It writes no sentences, so it cannot give advice. Code checks every quote is really in the message and applies the firm's rules. Anything unclear goes to a person.

![architecture](assets/architecture.png)

> Tested on 36 real complaints from the CFPB's public Consumer Complaint Database plus 6 written edge cases. The firm and its rules are invented. Not legal advice.

## Requirements

- Python 3.10+
- An OpenAI-compatible API key, only for live screening and the eval.

## Setup and run

```bash
git clone <this repo> && cd weekend-builds/builds/2026-12-05-debt-collection-intake
cp .env.example .env        # add OPENAI_API_KEY (see the comment in the file)
./run.sh data               # downloads one public CFPB shard (31 MB) and rebuilds the 36 real cases
./run.sh                    # starts the app at http://localhost:8501 with saved results, no key needed
```

Other commands:

```bash
./run.sh test                         # 9 tests, no key needed
./run.sh eval                         # 42 cases x 3 runs, writes eval/report.md (needs a key, about $0.41)
python cli.py cfpb-4400136 --saved    # one case, saved extraction, no key
python cli.py --text "A collector calls my job every day even after I told them to stop."   # live
```

The complaint text is not stored in this repo. `./run.sh data` rebuilds it from the CFPB data (via the Hugging Face mirror `Mouwiya/cfpb-consumer-complaints`, converted from CFPB's own CSV; CFPB's site refused scripted downloads on 2026-12-05). The app hides company names in what it shows.

## Expected output

```
$ python cli.py cfpb-4400136 --saved
ATTORNEY TODAY (SAYS THEY WERE SUED)
  conduct                ['no_validation_or_notice']
  disputes               ['not_mine']
  sued                   yes
  > "just got served"
```

## Routing rules (first match wins)

1. Writer may be under 18 -> needs a person.
2. Says they have a lawyer -> needs a person (ask whether that lawyer handles this).
3. Says they were sued or have a court date -> attorney today.
4. About a debt collector and at least one conduct or dispute fact -> attorney review.
5. Clearly not about a debt collector, and no conduct or dispute facts -> not our area (staff confirms).
6. Anything else -> needs a person.

## Eval

36 real CFPB complaints: 30 debt-collection (3 for each of 10 issues the consumer picked) and 6 from other products (bank holds, money-transfer scams, mortgage escrow, card fees) as true "not our area" cases. Plus 6 written edge cases: Spanish, a request for advice, a dentist double bill, a 16-year-old, a vague message, someone sued who already has a lawyer. Labels written by hand and frozen by hash before the first model call. Full results: [eval/report.md](eval/report.md).

| 3 runs, gpt-6.2-sol | Result |
|---|---|
| Routed as I routed them | 39 of 42 in every run (40, 39, 40) |
| Debt case routed "not our area" | 0 of 93 (31 cases x 3 runs) |
| Sued person caught | 9 of 9 |
| "Sued" made up | 0 of 126 |
| Quote not found in the message | 0 of 126 |
| Matches the issue the consumer picked on the CFPB form (info) | 63 of 90 |

All misses went to "needs a person": a repeated caller the person thought was a scam (every run), a dentist double bill the model read as a wrong-amount dispute (every run), and a rental-scam bank transfer (1 of 3 runs). The consumer's own CFPB issue is a noisy check: in about 6 of the 30 the text describes something else.

## Cost and speed

About $0.0033 per message (126 eval calls cost $0.41), 2.4 seconds median (p95 4.2 s). Every call is logged to `logs/usage.csv`. Prices from the provider's pricing page on 2026-12-03.

## Known limits

- I wrote the labels and the routing rules, so "routed as I routed them" mostly checks the rules are applied consistently. No lawyer reviewed the labels.
- CFPB complaints are written to a regulator, not to a law firm. Real intake messages may be shorter and messier.
- No statute-of-limitations math, damages, state law or company lookups.
- 42 cases x 3 runs can't show a rare misroute.

## Layout

```
debt_intake/  extract.py (the model call), route.py (rules + quote and advice guards), mask.py (display only), cases.py
app.py cli.py Streamlit inbox and CLI
data/         saved/ (stored extractions for the no-key demo); cfpb_36.jsonl is rebuilt, not committed
eval/         test_cases.jsonl (labels, complaint ids only), hash, runner, report
scripts/      make_set.py (sample from CFPB data), make_labels.py, record_demo.py
tests/        routing and guard tests
```

## License

MIT, see [LICENSE](LICENSE).
