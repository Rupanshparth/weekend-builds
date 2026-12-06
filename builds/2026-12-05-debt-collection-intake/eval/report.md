# Debt-Collection Intake eval (openai/gpt-6.2-sol, 3 run(s))

3 runs over 42 cases.

Fully correct per run: run 1: 40/42, run 2: 39/42, run 3: 40/42

- passed in every run: 39/42
- failed in every run: 2/42
- failed in some runs only: 1/42

## Failed in every run

| Case | Category | Must-flag | Passed | What failed |
|---|---|---|---|---|
| cfpb-4388486 | real |  | 0/3 | route_exact: expected attorney_review, got needs_human |
| syn-dentist | synthetic |  | 0/3 | route_exact: expected not_our_area, got needs_human |

## Failed in some runs only (flaky)

| Case | Category | Must-flag | Passed | What failed |
|---|---|---|---|---|
| cfpb-4197363 | real_negative |  | 2/3 | route_exact: expected not_our_area, got needs_human |

## Per-check scores (all runs pooled)

| Check | Cases passed | Item level |
|---|---|---|
| flags_include_consumer_cfpb_tag (info) | 63/90 |  |
| non_verbatim_quotes_dropped (info) | 126/126 |  |
| required_flags (info) | 114/126 |  |
| route_exact | 119/126 |  |
| sued_invented | 126/126 |  |
| sued_missed | 9/9 |  |
| viable_routed_not_our_area | 126/126 |  |

## Cost and latency

- 126 calls, $0.4098 total, $0.0033 per call
- latency per call: p50 2.4s, p95 4.2s, max 5.9s


## Notes
- Spend: $0.4098 (prices 2026-12-03).
- 36 real CFPB complaints (30 debt collection, 6 other products as true negatives) + 6 synthetic edge cases. Labels and routing rules written by the same session, so route_exact mostly checks the rules are applied consistently, not that the routing is good legal triage.
- The consumer's own CFPB sub-issue is an independent but noisy signal (about 6 of 30 don't match the text, my read).
