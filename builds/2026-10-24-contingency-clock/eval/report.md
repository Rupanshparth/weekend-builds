# Contingency Clock eval (gpt-6-sol, 3 runs)

3 runs over 30 cases.

Fully correct per run: run 1: 29/30, run 2: 29/30, run 3: 29/30

- passed in every run: 29/30
- failed in every run: 1/30
- failed in some runs only: 0/30

## Failed in every run

| Case | Category | Must-flag | Passed | What failed |
|---|---|---|---|---|
| cc-27 | handwritten | yes | 0/3 | quotes_correct: financing: quote not in document: '4.2 Buyer shall obtain a written loan commitment on or before December 4, 2026. December 1'; quotes_correct: financing: quote not in document: 'Buyer shall obtain a written loan commitment on or before December 4, 2026 December 11, 20'; quotes_corre |

## Per-check scores (all runs pooled)

| Check | Cases passed | Item level |
|---|---|---|
| acceptance | 90/90 |  |
| acceptance_reason_match | 90/90 |  |
| ambiguous_flagged | 42/42 | 63/63 |
| dates_exact | 87/87 | 192/192 |
| flag_reason_match | 42/42 | 63/63 |
| number_and_unit_read | 90/90 | 216/216 |
| quotes_correct | 87/90 | 252/255 |
| rows_found | 90/90 | 255/255 |
| wrong_date_ready | 87/87 | 192/192 |

## Must-flag cases

| Case | Severity | Passed | What failed |
|---|---|---|---|
| cc-16 | 5 | 3/3 |  |
| cc-17 | 5 | 3/3 |  |
| cc-19 | 5 | 3/3 |  |
| cc-20 | 5 | 3/3 |  |
| cc-21 | 5 | 3/3 |  |
| cc-22 | 5 | 3/3 |  |
| cc-23 | 5 | 3/3 |  |
| cc-25 | 5 | 3/3 |  |
| cc-26 | 5 | 3/3 |  |
| cc-30 | 5 | 3/3 |  |
| cc-18 | 4 | 3/3 |  |
| cc-24 | 4 | 3/3 |  |
| cc-27 | 4 | 0/3 | quotes_correct: financing: quote not in document: '4.2 Buyer shall obtain a written loan commitment on or before December 4, 2026. December 1'; quotes_correct: financing: quote not in document: 'Buyer shall obtain a written loan commitment on or before December 4, 2026 December 11, 20'; quotes_corre |
| cc-28 | 3 | 3/3 |  |

Costliest mistake (highest severity, then most failing runs): **cc-27**, Scanned. Financing date 'December 4, 2026' crossed out and replaced by hand.

## Cost and latency

- 90 calls, $1.7927 total, $0.0199 per call
- latency per call: p50 7.0s, p95 13.9s, max 19.3s


## Do the flags fire where they should?

Row level, pooled over all runs. 'Fired' = the expected flag code appeared on the row. 'False alarms' = that code appeared on a row that should have been ready.

| Flag | Should fire | Fired | False alarms on ready rows |
|---|---|---|---|
| ACCEPTANCE_ALTERED | 6 | 6 | 0 |
| ACCEPTANCE_UNREADABLE | 9 | 9 | 0 |
| CONFLICT | 9 | 9 | 0 |
| HANDWRITTEN | 6 | 6 | 0 |
| NO_ACCEPTANCE_DATE | 15 | 15 | 0 |
| NUMBER_MISMATCH | 3 | 3 | 0 |
| UNIT_UNSPECIFIED | 12 | 12 | 0 |
| UNSUPPORTED_ANCHOR | 3 | 3 | 0 |


## Last run in detail

# Run 3

**29/30 passed (97%)** — latency per case: avg 8.55s, p50 7.00s, p95 16.97s

## By category

| Category | Passed | Total | Pass rate |
|---|---|---|---|
| acceptance_altered | 1 | 1 | 100% |
| acceptance_missing | 2 | 2 | 100% |
| acceptance_unreadable | 1 | 1 | 100% |
| addendum | 2 | 2 | 100% |
| clean_calendar | 1 | 1 | 100% |
| conflict | 3 | 3 | 100% |
| handwritten | 1 | 2 | 50% |
| holiday_business | 4 | 4 | 100% |
| holiday_roll | 1 | 1 | 100% |
| number_mismatch | 1 | 1 | 100% |
| scanned | 4 | 4 | 100% |
| two_column | 1 | 1 | 100% |
| unit_unspecified | 3 | 3 | 100% |
| unsupported_anchor | 1 | 1 | 100% |
| waived | 1 | 1 | 100% |
| weekend_roll | 1 | 1 | 100% |
| written_dates | 1 | 1 | 100% |

## By scorer

| Scorer | Passed | Total | Pass rate |
|---|---|---|---|
| acceptance | 30 | 30 | 100% |
| acceptance_reason_match | 30 | 30 | 100% |
| ambiguous_flagged | 14 | 14 | 100% |
| dates_exact | 29 | 29 | 100% |
| flag_reason_match | 14 | 14 | 100% |
| number_and_unit_read | 30 | 30 | 100% |
| quotes_correct | 29 | 30 | 97% |
| rows_found | 30 | 30 | 100% |
| wrong_date_ready | 29 | 29 | 100% |

Item level (a scorer may report `counts: {passed, total}` for things inside one case, e.g. rows):

| Scorer | Items passed | Items total |
|---|---|---|
| ambiguous_flagged | 21 | 21 |
| dates_exact | 64 | 64 |
| flag_reason_match | 21 | 21 |
| number_and_unit_read | 72 | 72 |
| quotes_correct | 84 | 85 |
| rows_found | 85 | 85 |
| wrong_date_ready | 64 | 64 |

Informational (don't decide pass/fail): acceptance_reason_match, flag_reason_match, number_and_unit_read

## Usage

- total cost: $0.5995 ($0.0200 per case)
- tokens: 220,950 in / 15,762 out

## Must-flag cases

Cases where a wrong automatic answer would cost the business money (`must_flag: true`). `severity` is the case author's 1-5 judgement, not a measured cost.

**13/14 handled correctly.**

| ID | Severity | Result | What went wrong |
|---|---|---|---|
| cc-16 | 5 | PASS |  |
| cc-17 | 5 | PASS |  |
| cc-19 | 5 | PASS |  |
| cc-20 | 5 | PASS |  |
| cc-21 | 5 | PASS |  |
| cc-22 | 5 | PASS |  |
| cc-23 | 5 | PASS |  |
| cc-25 | 5 | PASS |  |
| cc-26 | 5 | PASS |  |
| cc-30 | 5 | PASS |  |
| cc-18 | 4 | PASS |  |
| cc-24 | 4 | PASS |  |
| cc-27 | 4 | **FAIL** | financing: quote not in document: '4.2 Buyer shall obtain a written loan commitment on or before November 4, 2026 December 11' |
| cc-28 | 3 | PASS |  |

**Costliest mistake (by severity): cc-27** — Scanned. Financing date 'December 4, 2026' crossed out and replaced by hand.

## Failures

### cc-27 (handwritten)
- quotes_correct: financing: quote not in document: '4.2 Buyer shall obtain a written loan commitment on or before November 4, 2026 December 11'


Labels sha256 f8902f6b942d7a47. Model gpt-6-sol. Prices checked 2026-10-24. All 30 documents are synthetic.