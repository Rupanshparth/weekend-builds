# PI Intake Screener eval (openai/gpt-6.2-sol, 3 run(s))

3 runs over 30 cases.

Fully correct per run: run 1: 30/30, run 2: 30/30, run 3: 30/30

- passed in every run: 30/30
- failed in every run: 0/30
- failed in some runs only: 0/30

## Per-check scores (all runs pooled)

| Check | Cases passed | Item level |
|---|---|---|
| date_matches_nhtsa_record | 90/90 |  |
| injured_yes_matches_nhtsa (info) | 75/90 |  |
| injury_read_when_nhtsa_injured | 45/45 |  |
| non_verbatim_quotes_dropped (info) | 90/90 |  |

## Cost and latency

- 90 calls, $0.2469 total, $0.0027 per call
- latency per call: p50 2.1s, p95 3.3s, max 5.1s


## Notes
- Spend: $0.2469 (prices 2026-12-03).
- Leads and labels were written by the same session under its own routing rules. This measures agreement with those rules on synthetic leads, not correct legal triage.
