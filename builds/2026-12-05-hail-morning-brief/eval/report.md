# Hail Morning Brief eval (openai/gpt-6.2-sol, 3 run(s))

3 runs over 40 cases.

Fully correct per run: run 1: 37/40, run 2: 37/40, run 3: 37/40

- passed in every run: 37/40
- failed in every run: 3/40
- failed in some runs only: 0/40

## Failed in every run

| Case | Category | Must-flag | Passed | What failed |
|---|---|---|---|---|
| spc-250515-140 | damage | yes | 0/3 | all_fields_right: mostly_smaller: False -> True |
| spc-250425-28 | damage | yes | 0/3 | all_fields_right: source: social_or_public -> unknown |
| spc-250429-18 | correction |  | 0/3 | all_fields_right: source: trained_or_official -> unknown |

## Per-check scores (all runs pooled)

| Check | Cases passed | Item level |
|---|---|---|
| all_fields_right | 111/120 |  |
| damage (info) | 120/120 |  |
| damage_invented | 120/120 |  |
| damage_missed | 30/30 |  |
| is_correction (info) | 120/120 |  |
| mostly_smaller (info) | 117/120 |  |
| source (info) | 114/120 |  |
| wrongly_read_as_trained | 120/120 |  |

## Must-flag cases

| Case | Severity | Passed | What failed |
|---|---|---|---|
| spc-250515-73 | None | 3/3 |  |
| spc-250531-3 | None | 3/3 |  |
| spc-250525-88 | None | 3/3 |  |
| spc-250515-140 | None | 0/3 | all_fields_right: mostly_smaller: False -> True |
| spc-250423-98 | None | 3/3 |  |
| spc-250423-69 | None | 3/3 |  |
| spc-250505-38 | None | 3/3 |  |
| spc-250425-28 | None | 0/3 | all_fields_right: source: social_or_public -> unknown |
| spc-250425-26 | None | 3/3 |  |
| spc-250423-5 | None | 3/3 |  |
| spc-250417-46 | None | 3/3 |  |
| spc-250417-41 | None | 3/3 |  |
| spc-250403-41 | None | 3/3 |  |
| spc-250425-23 | None | 3/3 |  |
| spc-250429-41 | None | 3/3 |  |
| spc-250519-229 | None | 3/3 |  |
| spc-250401-66 | None | 3/3 |  |

Costliest mistake (highest severity, then most failing runs): **spc-250515-140**, Tennis-Baseball sized hail causing significant damage to veh

## Cost and latency

- 120 calls, $0.1428 total, $0.0012 per call
- latency per call: p50 1.4s, p95 2.1s, max 24.9s


## Notes
- Spend: $0.1428 (prices 2026-12-03).
- 40 real NOAA SPC hail report comments (April-May 2025), sampled by what the comment says. Labels written by the same session; this checks reading the comments, not whether a county actually had roof damage.
