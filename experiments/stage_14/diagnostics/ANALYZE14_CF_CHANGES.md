# analyze14_cf.py: correction and validation log

All versions are preserved:

- `analyze14_cf.v0_original.py`: the first version, reconstructed exactly by reversing C1 and C2. It was never committed.
- `validation/analyze14_cf.rev1.py`: revision 1.
- `analyze14_cf.py`: the current version, revision 2.

The counterfactual experiment (`cf14_library.py`) was **not** modified at any point. Its job was queued before these corrections and runs the file as written.

## Corrections

| # | Revision | Defect | Correction | How it was found |
|---|---|---|---|---|
| C1 | 0 → 1 | The transfer step evaluated the start program as `C.evaluate(S11._jsonable(seed))`, passing a JSON dict where a program object is expected | Evaluate the seed program object directly | Code review. Test T3c shows the v0 call happened to run and give identical scores, so C1 changes no number. It is kept for type-correctness. |
| C2 | 0 → 1 | The SD helper divided by zero when n = 1 | Return `None` for n < 2 | Crash on the replicate-0 test |
| C3 | 0 → 1 | Replicates missing from any variant were **silently dropped** (statistics used the intersection of available replicates) | Fail closed: exit 4 unless every variant has replicates 0–31 exactly once with 8 generations each. Every summary states its n, and each pairwise statistic lists the replicates it excluded. | User review request (denominators) |
| C4 | 0 → 1 | Primitive utility was only compared within a variant | Compare against controls: retains using a validated primitive vs retains using a scrambled primitive vs all C_EMPTY retains (unpaired bootstrap), plus paired lineage-level differences as the primary test | User review request |
| C5 | 0 → 1 | Transfer results sat next to the primary outcomes | Moved to a separately labelled `exploratory_secondary_cross_domain_transfer` section | User review request |
| C6 | 0 → 1 | "False positive rate" overstated what is measured | Renamed `unconfirmed_retain_rate`, with a note that it is a noisy proxy | Self-review |
| C7 | 0 → 1 | Some summaries had no n | Explicit n on every summary | Self-review |
| C8 | 1 → 2 | With `--allow-incomplete`, a row with 7 generations or a retained generation lacking `confirm_gain` **crashed** the analysis instead of being handled. The fail-closed path was already correct (exit 4). | Such rows are quarantined: removed from analysis, listed in `data_problems` (both the defect and the quarantine), and their replicate is counted as missing | Validation run 1: T5 failed 2 of 5 cases |

## Test corrections

| Test | Defect in the test | Correction |
|---|---|---|
| T4b | The "exact" comparator used an order-statistic convention (`means[int(0.975·27) − 1]`), not the bootstrap CDF quantile. It passed only within one support point. | Exact CDF quantiles (lower: smallest x with F(x) > 0.025; upper: smallest x with F(x) ≥ 0.975), with **exact** agreement required. This is stricter, not weaker. |

## Validation runs (all preserved in `validation/`)

| Run | Code | Data | Result |
|---|---|---|---|
| 1 | revision 1 | synthetic fixtures + real replicate 0 | **26/28 FAIL** (T5 "row with 7 generations", T5 "retained generation without confirm_gain"): `TEST_RUN1_rev1_rep0_26of28_FAIL.json` |
| 2 | revision 2 | same as run 1 (the 28 original tests, T4b corrected) | **28/28 PASS**: `TEST_RUN2_rev2_rep0_28of28.json` |
| 3 | revision 2 | same + T9a–T9f (explicit quarantine, accounting, CDF quantile and determinism tests) | **34/34 PASS**: `TEST_RUN3_rev2_rep0.json` |
| 4 | revision 2 | + complete 96-lineage dataset (T2c, T2d with real 1- and 2-replicate subsets, T2e, T9g) | **39/39 PASS**: `TEST_RUN4_rev2_rep0_full96.json` |

Also checked: the replicate-0 harness run (made before the full job) and replicate 0 of the full job produced identical rows for all three variants.

## Verdict-code audit (audit14_verdicts.py)

| Revision | Defect | Result |
|---|---|---|
| 0 | Undefined (NaN) shares compared unequal to themselves, so the agreement check failed on the replicate-0 smoke data | preserved: `validation/audit14_verdicts.rev0.py`, `validation/AUDIT_SMOKE_rev0_rep0_FAIL_nan_compare.json` |
| 1 | Matching undefined values count as agreement. An undefined share sum is recorded as N/A, never as a pass. | smoke: PASS_WITH_NA (`validation/AUDIT_SMOKE_rev1_rep0_PASS_WITH_NA.json`); full data: **PASS 6/6** (`D14V_VERDICT_AUDIT.json`) |

## Verifier

`verifier/verify14_diag.py` revision 0 is preserved as `validation/verify14_diag.rev0.py`. Revision 1 adds:

- check 8: accounting and quarantine;
- check 9: recomputation of the E1–E6 verdicts, the audit and the L verdicts;
- check 10: `--with-tests`, which re-runs this validation suite on the published data.
