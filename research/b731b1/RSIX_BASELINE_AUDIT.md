# RSIX baseline audit: `cainstudio/cain-42-rsi-x` main @ 4d443f3 (session b731b1, 2026-12-19)

Labels: **[F]** verified fact (command or file given) · **[H]** hypothesis · **[P]** proposed change.

## What was checked
| Check | Result |
|---|---|
| Remote | `main` = 4d443f3, created 00:01:17Z and pushed 00:08:20Z on 19 Dec by the owner account; 371 files, 245 JSON **[F]** |
| `verification/offline_verifier.py` on a copy | ok, 65 checks, 0 errors **[F]** |
| `verification/tamper_tests/tamper_test.py` on a copy | 3/3 detected **[F]** |
| What those checks cover | file existence, `verification/SHA256SUMS.txt`, G0–G5 lineage consistency, summary-vs-file agreement. No experiment is re-executed and G6–G10 lineage is not checked **[F]** (read `offline_verifier.py`) |
| `experiments/baseline_snapshot/SHA256SUMS.txt` (written 23:26:53 on 18 Dec) vs the snapshot's own files | 130 match, **4 differ** (`run_rsix.py`, `candidate_generation/generator.py`, `invention_engine/invent.py`, `self_modification/self_modify.py`), 2 missing. The snapshot code is dated 23:30:42, after the code edits began **[F]** |
| Re-execution of `run_rsix.py run` from the snapshot code (scratch copy) | G0–G2 adoption decisions reproduce; **the G3 policy diverges** (published `pol_d0686a66`, re-run keeps `pol_53a5b217`); re-run G5 policy `pol_91ff9b2a` vs published `pol_3f247f3d`. Crashes at invention-provenance writing (exit 1). Outputs in `dev/reexec_G0_G5/` **[F]** |
| G6–G10 sealed scores | `generations/G6–G10/evaluation.json` use the campaign-2 salt and modified evaluator (G6–G9 0.5808, G10 0.6640). The campaign-2 report table uses the original suite (G6–G9 0.5648, G10 0.5723). Both appear in the repository; the README quotes only the second **[F]** |
| "Inventions" adopted (G1 `inv_e9aeaa4853`, G10 `inv_ebc9546d87`) | both are the human-written `epsilon_decay` template with sampled parameters **[F]** (`generations/G*/mechanism.json`) |
| G7's policy | identical to G5's (`pol_3f247f3d`). The campaign-2 "selected G7" test is a test of the G5 policy **[F]** |
| Campaign-2 "preregistration" | written by `run_campaign2.py` itself, 12 s before its results **[F]** (file times; code at `run_campaign2.py:129`) |
| `experiments/ps1_objective_repair/ps1_results.json` | no runner script in the repository. It is unrelated to the PS1 study of `cain43-rsi-improver-001` (branch `la-dev-b731b1`) despite the name **[F]** |

## Status labels on `main` that the evidence does not support
| Label on `main` | Evidence | Supported label |
|---|---|---|
| Autonomous invention: PARTIAL | every adopted mechanism is a parameterised human template | NOT ESTABLISHED |
| Generational inheritance: REPRODUCED LOCALLY | consistency-checked only; re-execution diverges at G3 | NOT REPRODUCED (policy lineage); mechanism lineage G0–G2 reproduced |
| Autonomous research: PARTIAL | experiments designed by AI sessions following human briefs | NOT TESTED |
| Cross-domain transfer: PARTIAL, SYNTHETIC | SCHED/ROUTE come from the same generator style; no post-G5 gain | NOT ESTABLISHED (synthetic shift only) |
