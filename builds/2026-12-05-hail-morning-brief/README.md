# Hail Morning Brief

Takes one day of real NOAA hail reports and ranks the counties a roofing company should look at first, with damage mentions and flags for weak evidence.

![demo](assets/demo.gif)

The AI only reads each report's free-text comment: who reported it, what damage it mentions, whether most hail was smaller than the max, and whether it corrects an earlier report. Plain code groups by county and applies the rules. It never says a roof was hit.

![architecture](assets/architecture.png)

> Real data: NOAA Storm Prediction Center daily hail reports (US government, public domain), April-May 2025. SPC lists hail of 1 inch and up; files are preliminary.

## Requirements

- Python 3.10+
- An OpenAI-compatible API key, only for the eval and new days. The 2 sample days open with saved reads, no key.

## Setup and run

```bash
git clone <this repo> && cd weekend-builds/builds/2026-12-05-hail-morning-brief
cp .env.example .env        # add OPENAI_API_KEY (see the comment in the file)
./run.sh                    # app at http://localhost:8501, saved reads for 2025-04-23 and 2025-05-05
```

Other commands:

```bash
./run.sh test                  # 7 tests, no key needed
./run.sh eval                  # 40 real comments x 3 runs, writes eval/report.md (needs a key, about $0.15)
python cli.py 250423           # county list for one saved day, no key
python scripts/run_day.py 250519   # read a new day (needs a key, about $0.001 per comment)
```

## Expected output

```
$ python cli.py 250423
103 hail reports, 49 counties, 17 worth a look
  worth a look  Castro, TX  up to 3.50 in  reports 4  damage -
  worth a look  Moore, TX  up to 2.75 in  reports 3  damage ['vehicle']
```

## Rules

1. A correction is not counted as a new report.
2. Confirmed = a trained or official source (spotter, emergency manager, police, NWS, CoCoRaHS, research team), or 2+ reports from 2 different known sources, or 30+ minutes apart.
3. Flags: app reports only; source not stated; not confirmed; most hail smaller than the max.
4. Worth a look = confirmed and not "mostly smaller". Everything else = check first. Ranked by size, then damage, then report count.

## Eval

40 real report comments, sampled by what they say (10 with damage, 10 with mixed sizes, 6 corrections, 7 mPING app reports, 7 other). Hand labels frozen by hash before the first model call. Full results: [eval/report.md](eval/report.md).

| 3 runs, gpt-6.2-sol | Result |
|---|---|
| All four fields read as I read them | 37 of 40 in every run |
| Damage made up | 0 of 120 |
| Damage mention missed | 0 of 30 |
| Read as a trained/official source when it wasn't | 0 of 120 |

The same 3 misses every run, all close calls on my labels: "Tennis-Baseball sized" read as a size range, and two reports relayed through other people read as source unknown.

The county rules were also run on 2 full real days and read by hand (2025-04-23: 17 of 49 counties worth a look; 2025-05-05: 12 of 48).

## Cost and speed

About $0.0012 per report comment (120 eval calls cost $0.14), 1.4 s median (p95 2.1 s). Reading a full storm day of ~65 comments costs about 8 cents. Prices from the provider's pricing page on 2026-12-03.

## Known limits

- No ground truth for roof damage: nothing here shows which counties had claims.
- SPC files are preliminary and run 12Z to 12Z, so an early-morning pull can miss late reports.
- 40 labelled comments, labels mine.
- County level only: no maps, hail swaths or addresses.

## Layout

```
hail/       extract.py (the model call), brief.py (county rules), day.py (CSV loader)
app.py cli.py Streamlit and CLI
data/       spc/ (31 NOAA files), hail_40.jsonl (eval sample), saved/ (reads for 2 full days)
eval/       test_cases.jsonl, hash, runner, report
scripts/    make_set.py, make_labels.py, run_day.py, record_demo.py
tests/      county rule tests
```

## License

MIT, see [LICENSE](LICENSE).
