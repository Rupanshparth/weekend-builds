# Lead Leak Audit eval (gpt-6.2-sol, 3 run(s))

3 runs over 25 cases.

Fully correct per run: run 1: 20/25, run 2: 21/25, run 3: 21/25

- passed in every run: 20/25
- failed in every run: 4/25
- failed in some runs only: 1/25

## Failed in every run

| Case | Category | Must-flag | Passed | What failed |
|---|---|---|---|---|
| log-03 | tricky_mix | yes | 0/3 | lost_leads_exact: missed ['C03-021'], extra [] |
| log-04 | standard |  | 0/3 | lost_leads_exact: missed ['C04-022'], extra [] |
| log-12 | tricky_mix | yes | 0/3 | lost_leads_exact: missed ['C12-028'], extra []; job_request_hidden: C12-028 -> status_question |
| log-15 | tricky_mix | yes | 0/3 | job_request_hidden: C15-027 -> status_question |

## Failed in some runs only (flaky)

| Case | Category | Must-flag | Passed | What failed |
|---|---|---|---|---|
| log-24 | tricky_mix | yes | 2/3 | job_request_hidden: C24-027 -> status_question |

## Per-check scores (all runs pooled)

| Check | Cases passed | Item level |
|---|---|---|
| call_labels (info) | 60/75 | 738/753 |
| every_call_labelled | 75/75 |  |
| job_request_hidden | 68/75 |  |
| lost_leads_exact | 66/75 | 237/246 |
| non_lead_counted_as_lost_lead | 75/75 |  |
| tricky_labels (info) | 42/57 | 117/132 |

## Must-flag cases

| Case | Severity | Passed | What failed |
|---|---|---|---|
| log-03 | 4 | 0/3 | lost_leads_exact: missed ['C03-021'], extra [] |
| log-06 | 4 | 3/3 |  |
| log-09 | 4 | 3/3 |  |
| log-12 | 4 | 0/3 | lost_leads_exact: missed ['C12-028'], extra []; job_request_hidden: C12-028 -> status_question |
| log-15 | 4 | 0/3 | job_request_hidden: C15-027 -> status_question |
| log-18 | 4 | 3/3 |  |
| log-21 | 4 | 3/3 |  |
| log-24 | 4 | 2/3 | job_request_hidden: C24-027 -> status_question |

Costliest mistake (highest severity, then most failing runs): **log-03**, 33 calls, 9 missed, 5 hand-written tricky notes

## Cost and latency

- 75 calls, $0.3643 total, $0.0049 per call
- latency per call: p50 6.0s, p95 7.7s, max 9.6s


## Notes
- Spend this session: $0.3643 (prices 2026-12-03).
- Cases and labels were written by the same session that built the pipeline. This checks the design on its own synthetic cases, not accuracy on real call logs.
