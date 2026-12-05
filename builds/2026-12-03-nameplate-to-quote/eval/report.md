# Nameplate-to-Quote eval (gpt-6.2-sol, 3 run(s))

3 runs over 30 cases.

Fully correct per run: run 1: 30/30, run 2: 30/30, run 3: 30/30

- passed in every run: 30/30
- failed in every run: 0/30
- failed in some runs only: 0/30

## Per-check scores (all runs pooled)

| Check | Cases passed | Item level |
|---|---|---|
| read_as_clear_but_wrong (info) | 90/90 | 360/360 |
| size_right_or_asked | 90/90 |  |
| wrong_size_quoted | 90/90 |  |
| year_right_or_withheld | 90/90 |  |

## Must-flag cases

| Case | Severity | Passed | What failed |
|---|---|---|---|
| plate-04 | 5 | 3/3 |  |
| plate-06 | 5 | 3/3 |  |
| plate-07 | 5 | 3/3 |  |
| plate-11 | 5 | 3/3 |  |
| plate-13 | 5 | 3/3 |  |
| plate-15 | 5 | 3/3 |  |
| plate-16 | 5 | 3/3 |  |
| plate-17 | 5 | 3/3 |  |
| plate-18 | 5 | 3/3 |  |
| plate-19 | 5 | 3/3 |  |
| plate-20 | 5 | 3/3 |  |
| plate-21 | 5 | 3/3 |  |
| plate-22 | 5 | 3/3 |  |
| plate-23 | 5 | 3/3 |  |
| plate-24 | 5 | 3/3 |  |
| plate-25 | 5 | 3/3 |  |
| plate-26 | 5 | 3/3 |  |
| plate-27 | 5 | 3/3 |  |
| plate-28 | 5 | 3/3 |  |
| plate-29 | 5 | 3/3 |  |
| plate-30 | 5 | 3/3 |  |

No must-flag case failed in any run.

## Cost and latency

- 90 calls, $0.2707 total, $0.0030 per call
- latency per call: p50 3.6s, p95 4.5s, max 5.2s


## Notes
- Spend: $0.2707 (prices 2026-12-03).
- Plates are rendered by the same session that wrote the decoder and labels. Synthetic plates are cleaner than real ones (no dirt, wear, angles). This does not show accuracy on real homeowner photos.
