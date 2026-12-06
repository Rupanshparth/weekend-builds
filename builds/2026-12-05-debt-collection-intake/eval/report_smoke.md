# Debt-Collection Intake eval (openai/gpt-6.2-sol, 1 run(s))

1 runs over 3 cases.

Fully correct per run: run 1: 3/3

- passed in every run: 3/3
- failed in every run: 0/3
- failed in some runs only: 0/3

## Per-check scores (all runs pooled)

| Check | Cases passed | Item level |
|---|---|---|
| flags_include_consumer_cfpb_tag (info) | 0/1 |  |
| non_verbatim_quotes_dropped (info) | 3/3 |  |
| required_flags (info) | 3/3 |  |
| route_exact | 3/3 |  |
| sued_invented | 3/3 |  |
| sued_missed | 1/1 |  |
| viable_routed_not_our_area | 3/3 |  |

## Cost and latency

- 3 calls, $0.0084 total, $0.0028 per call
- latency per call: p50 3.3s, p95 3.6s, max 3.6s


## Notes
- Spend: $0.0084 (prices 2026-12-03).
- 36 real CFPB complaints (30 debt collection, 6 other products as true negatives) + 6 synthetic edge cases. Labels and routing rules written by the same session, so route_exact mostly checks the rules are applied consistently, not that the routing is good legal triage.
- The consumer's own CFPB sub-issue is an independent but noisy signal (about 6 of 30 don't match the text, my read).
