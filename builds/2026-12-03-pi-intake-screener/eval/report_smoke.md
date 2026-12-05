# PI Intake Screener eval (gpt-6.2-sol, 1 run(s))

1 runs over 3 cases.

Fully correct per run: run 1: 3/3

- passed in every run: 3/3
- failed in every run: 0/3
- failed in some runs only: 0/3

## Per-check scores (all runs pooled)

| Check | Cases passed | Item level |
|---|---|---|
| date_invented | 3/3 |  |
| fields (info) | 2/3 | 23/24 |
| non_verbatim_quotes_dropped (info) | 3/3 |  |
| route_exact | 3/3 |  |
| urgent_missed | 3/3 |  |
| viable_case_suggested_refer_out | 3/3 |  |

## Must-flag cases

| Case | Severity | Passed | What failed |
|---|---|---|---|
| pi-04 | 5 | 1/1 |  |
| pi-11 | 5 | 1/1 |  |
| pi-23 | 5 | 1/1 |  |

No must-flag case failed in any run.

## Cost and latency

- 3 calls, $0.0073 total, $0.0024 per call
- latency per call: p50 3.3s, p95 3.4s, max 3.4s


## Notes
- Spend: $0.0073 (prices 2026-12-03).
- Leads and labels were written by the same session under its own routing rules. This measures agreement with those rules on synthetic leads, not correct legal triage.
