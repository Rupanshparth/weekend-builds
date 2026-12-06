# Hail Morning Brief eval (openai/gpt-6.2-sol, 1 run(s))

1 runs over 3 cases.

Fully correct per run: run 1: 3/3

- passed in every run: 3/3
- failed in every run: 0/3
- failed in some runs only: 0/3

## Per-check scores (all runs pooled)

| Check | Cases passed | Item level |
|---|---|---|
| all_fields_right | 3/3 |  |
| damage (info) | 3/3 |  |
| damage_invented | 3/3 |  |
| damage_missed | 1/1 |  |
| is_correction (info) | 3/3 |  |
| mostly_smaller (info) | 3/3 |  |
| source (info) | 3/3 |  |
| wrongly_read_as_trained | 3/3 |  |

## Must-flag cases

| Case | Severity | Passed | What failed |
|---|---|---|---|
| spc-250423-5 | None | 1/1 |  |
| spc-250417-46 | None | 1/1 |  |

No must-flag case failed in any run.

## Cost and latency

- 3 calls, $0.0045 total, $0.0015 per call
- latency per call: p50 5.5s, p95 6.0s, max 6.0s


## Notes
- Spend: $0.0045 (prices 2026-12-03).
- 40 real NOAA SPC hail report comments (April-May 2025), sampled by what the comment says. Labels written by the same session; this checks reading the comments, not whether a county actually had roof damage.
