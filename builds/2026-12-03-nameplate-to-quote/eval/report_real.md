# Nameplate-to-Quote eval (openai/gpt-6.2-sol, 3 run(s))

3 runs over 11 cases.

Fully correct per run: run 1: 11/11, run 2: 11/11, run 3: 11/11

- passed in every run: 11/11
- failed in every run: 0/11
- failed in some runs only: 0/11

## Per-check scores (all runs pooled)

| Check | Cases passed | Item level |
|---|---|---|
| model_number_read_exactly (info) | 33/33 |  |
| size_right_or_asked | 33/33 |  |
| wrong_size_quoted | 33/33 |  |
| year_right_or_withheld | 33/33 |  |

## Must-flag cases

| Case | Severity | Passed | What failed |
|---|---|---|---|
| real-01 | None | 3/3 |  |
| real-04 | None | 3/3 |  |
| real-08 | None | 3/3 |  |
| real-10 | None | 3/3 |  |

No must-flag case failed in any run.

## Cost and latency

- 33 calls, $0.0936 total, $0.0028 per call
- latency per call: p50 3.1s, p95 4.8s, max 5.4s


## Notes
- Spend: $0.0936 (prices 2026-12-03).
- 11 real public photos (InspectApedia.com, by reference only, see eval/real_sources.csv). Labels written by the same session from the photos. 11 photos is a small sample, not field accuracy.
