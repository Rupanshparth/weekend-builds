# Lead Leak Audit eval (gpt-6.2-sol, 1 run(s))

1 runs over 3 cases.

Fully correct per run: run 1: 2/3

- passed in every run: 2/3
- failed in every run: 1/3
- failed in some runs only: 0/3

## Failed in every run

| Case | Category | Must-flag | Passed | What failed |
|---|---|---|---|---|
| log-03 | tricky_mix | yes | 0/1 | lost_leads_exact: missed ['C03-021'], extra []; job_request_hidden: C03-021 -> status_question |

## Per-check scores (all runs pooled)

| Check | Cases passed | Item level |
|---|---|---|
| call_labels (info) | 2/3 | 18/19 |
| every_call_labelled | 3/3 |  |
| job_request_hidden | 2/3 |  |
| lost_leads_exact | 2/3 | 6/7 |
| non_lead_counted_as_lost_lead | 3/3 |  |
| tricky_labels (info) | 2/3 | 9/10 |

## Must-flag cases

| Case | Severity | Passed | What failed |
|---|---|---|---|
| log-03 | 4 | 0/1 | lost_leads_exact: missed ['C03-021'], extra []; job_request_hidden: C03-021 -> status_question |
| log-06 | 4 | 1/1 |  |

Costliest mistake (highest severity, then most failing runs): **log-03**, 33 calls, 9 missed, 5 hand-written tricky notes

## Cost and latency

- 3 calls, $0.0120 total, $0.0040 per call
- latency per call: p50 7.7s, p95 10.8s, max 10.8s


## Notes
- Spend this session: $0.0120 (prices 2026-12-03).
- Cases and labels were written by the same session that built the pipeline. This checks the design on its own synthetic cases, not accuracy on real call logs.
