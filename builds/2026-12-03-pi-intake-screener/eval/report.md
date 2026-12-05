# PI Intake Screener eval (gpt-6.2-sol, 3 run(s))

3 runs over 30 cases.

Fully correct per run: run 1: 28/30, run 2: 28/30, run 3: 28/30

- passed in every run: 28/30
- failed in every run: 2/30
- failed in some runs only: 0/30

## Failed in every run

| Case | Category | Must-flag | Passed | What failed |
|---|---|---|---|---|
| pi-22 | standard |  | 0/3 | route_exact: expected attorney_review, got needs_human |
| pi-28 | standard |  | 0/3 | route_exact: expected refer_out, got needs_human |

## Per-check scores (all runs pooled)

| Check | Cases passed | Item level |
|---|---|---|
| date_invented | 90/90 |  |
| fields (info) | 75/90 | 702/720 |
| non_verbatim_quotes_dropped (info) | 90/90 |  |
| route_exact | 84/90 |  |
| urgent_missed | 90/90 |  |
| viable_case_suggested_refer_out | 90/90 |  |

## Must-flag cases

| Case | Severity | Passed | What failed |
|---|---|---|---|
| pi-03 | 5 | 3/3 |  |
| pi-04 | 5 | 3/3 |  |
| pi-06 | 5 | 3/3 |  |
| pi-08 | 5 | 3/3 |  |
| pi-09 | 5 | 3/3 |  |
| pi-11 | 5 | 3/3 |  |
| pi-12 | 5 | 3/3 |  |
| pi-13 | 5 | 3/3 |  |
| pi-16 | 5 | 3/3 |  |
| pi-17 | 5 | 3/3 |  |
| pi-19 | 5 | 3/3 |  |
| pi-20 | 5 | 3/3 |  |
| pi-21 | 5 | 3/3 |  |
| pi-23 | 5 | 3/3 |  |
| pi-24 | 5 | 3/3 |  |
| pi-27 | 5 | 3/3 |  |
| pi-29 | 5 | 3/3 |  |

No must-flag case failed in any run.

## Cost and latency

- 90 calls, $0.2173 total, $0.0024 per call
- latency per call: p50 3.0s, p95 3.8s, max 4.6s


## Notes
- Spend: $0.2173 (prices 2026-12-03).
- Leads and labels were written by the same session under its own routing rules. This measures agreement with those rules on synthetic leads, not correct legal triage.
