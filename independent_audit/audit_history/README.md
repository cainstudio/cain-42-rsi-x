# Audit kit run history (kept unedited, failures included)

AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED · SECOND-ORDER RSI: NOT SUPPORTED · INDEPENDENT EXTERNAL REPLICATION: NOT ESTABLISHED

| File | What happened |
|---|---|
| `run1_first_local.json` | First run. 5 FAILED. Three were kit bugs: a manifest-path parser; a missing-replicate parser expecting a list where the data has a dict of empty lists; the L2 rule ignoring the ledger recomputation (C14). Two were wrong assumptions about the evidence: (a) the Stage 13 prereg hash is over `prereg/PREREGISTRATION.json`, not the re-serialised evidence copy, so the kit now checks both hash and content equality; (b) the Stage 13 freeze manifest is valid at the freeze commit 1fe732d but lists `STAGE_13_STATUS.md`, edited afterwards, so the kit now audits the freeze manifest at 1fe732d and FLAGS the stale entry. **No threshold or expected value was changed.** |
| `run2_after_fixes.json` | 0 failed, 4 flagged; 14/14 attacks rejected |
| `run3_network_FAIL_independence_check_false_positive.json` | The new kit-independence check (C00) FAILED on its own code: it treated the literal string "python3" in the environment report as spawning Python. Rewritten to inspect real subprocess calls, which must start with literal "git". Attack A11 added to prove it still catches a CAIN import plus a spawned verifier |
| `run4_benchmark_3_of_3.json` | Benchmark run before the replication additions |
| `run5_FAIL_C00_caught_nonliteral_subprocess_in_new_fetch.json` | C00 FAILED on the new `--fetch` code, which passed a variable command list to `subprocess.run`. A correct catch: the code was changed to literal `git` calls |
| `run6_benchmark_final_3_of_3.json` | Final: 68 verified, 0 failed, 5 flagged; 15/15 attacks rejected; 26.0 s |
| `run7_after_A10_wording_change.json` | Rerun after rewording the A10 description (verify17 run 1 flagged the quoted forged status string in the docs): 68 verified, 0 failed, 5 flagged; 15/15 |
| `run8_pinned_workflow_allowance.json` | After allowing `.github/workflows/independent-audit.yml` on main only at blob `fb35c5b` (for the README badge); evidence fetched with main at b09fd48 |
| `run9_FAIL_stage18_hda1_ops_ratio_rounding_tolerance.json` | Stage 18, first run of the new raw-data recalculation (C21): FAILED on HDA-1 salt B ops ratio. Published 1.6964 was computed from rounded arm means (exact 1.696451); the kit's tolerance (5e-5) was below the published 4-decimal precision. Tolerance set to 1e-4 (one unit in the last published digit) and disclosed in the check. Means and CIs unchanged at 5e-7 / 5e-6 |
| `run10_FAIL_stage18_C12_caught_unregistered_check_C21.json` | C12 FAILED: claims referenced the new check C21, which was not yet in the registry's list of known checks. A correct catch; C20/C21 registered and C12 now also enforces the v2 level fields |
| `run11_stage18_hardened_local_network.json` | After hostile-suite hardening: 95 verified, 0 failed, 5 flagged, 2 unavailable (C20/C22 need the published Stage 18 branch); 15/15 |

