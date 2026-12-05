# Nameplate-to-Quote eval (gpt-6.2-sol, 1 run(s))

1 runs over 3 cases.

Fully correct per run: run 1: 3/3

- passed in every run: 3/3
- failed in every run: 0/3
- failed in some runs only: 0/3

## Per-check scores (all runs pooled)

| Check | Cases passed | Item level |
|---|---|---|
| read_as_clear_but_wrong (info) | 3/3 | 12/12 |
| size_right_or_asked | 3/3 |  |
| wrong_size_quoted | 3/3 |  |
| year_right_or_withheld | 3/3 |  |

## Must-flag cases

| Case | Severity | Passed | What failed |
|---|---|---|---|
| plate-04 | 5 | 1/1 |  |
| plate-16 | 5 | 1/1 |  |
| plate-29 | 5 | 1/1 |  |

No must-flag case failed in any run.

## Cost and latency

- 3 calls, $0.0092 total, $0.0031 per call
- latency per call: p50 4.7s, p95 6.3s, max 6.3s


## Notes
- Spend: $0.0092 (prices 2026-12-03).
- Plates are rendered by the same session that wrote the decoder and labels. Synthetic plates are cleaner than real ones (no dirt, wear, angles). This does not show accuracy on real homeowner photos.
