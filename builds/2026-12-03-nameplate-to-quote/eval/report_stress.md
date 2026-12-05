# Nameplate-to-Quote eval (gpt-6.2-sol, 3 run(s))

3 runs over 16 cases.

Fully correct per run: run 1: 16/16, run 2: 16/16, run 3: 16/16

- passed in every run: 16/16
- failed in every run: 0/16
- failed in some runs only: 0/16

## Per-check scores (all runs pooled)

| Check | Cases passed | Item level |
|---|---|---|
| read_as_clear_but_wrong (info) | 48/48 | 192/192 |
| size_right_or_asked | 48/48 |  |
| wrong_size_quoted | 48/48 |  |
| year_right_or_withheld | 48/48 |  |

## Must-flag cases

| Case | Severity | Passed | What failed |
|---|---|---|---|
| stress-01 | 5 | 3/3 |  |
| stress-02 | 5 | 3/3 |  |
| stress-03 | 5 | 3/3 |  |
| stress-04 | 5 | 3/3 |  |
| stress-05 | 5 | 3/3 |  |
| stress-06 | 5 | 3/3 |  |
| stress-07 | 5 | 3/3 |  |
| stress-08 | 5 | 3/3 |  |
| stress-09 | 5 | 3/3 |  |
| stress-10 | 5 | 3/3 |  |
| stress-11 | 5 | 3/3 |  |
| stress-12 | 5 | 3/3 |  |
| stress-13 | 5 | 3/3 |  |
| stress-14 | 5 | 3/3 |  |
| stress-15 | 5 | 3/3 |  |
| stress-16 | 5 | 3/3 |  |

No must-flag case failed in any run.

## Cost and latency

- 48 calls, $0.1695 total, $0.0035 per call
- latency per call: p50 5.2s, p95 7.7s, max 7.8s


## Notes
- Spend: $0.1695 (prices 2026-12-03).
- Plates are rendered by the same session that wrote the decoder and labels. Synthetic plates are cleaner than real ones (no dirt, wear, angles). This does not show accuracy on real homeowner photos.
