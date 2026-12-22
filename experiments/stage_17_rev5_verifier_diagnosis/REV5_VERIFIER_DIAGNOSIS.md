# Stage 17 Phase 3: diagnosis of the rev5 verifier's 39/40 result

**REVIEW PROPOSAL — NOT FROZEN — NOT AUTHORIZED.**

AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED · SECOND-ORDER RSI: NOT SUPPORTED · INDEPENDENT EXTERNAL REPLICATION: NOT ESTABLISHED

This branch, `campaign-governed-rsi-stage17-rev5-verifier-diagnosis-2026-12-22`, is based on the Stage 16 head `a7e0d06`.
- **The rev5 handoff, its verifier and its recorded results are not modified.**
- **The original verifier still gives 39/40, and that result stands.**

## 1. The failing assertion (VERIFIED)

- File: `experiments/stage_15_proposal/rev5_handoff/verify15_rev5.py` at `e96baed`.
- Constant: line 20, `MAIN = "7a138bed36880f92a1f70f0ff16bd1a6be408a74"`.
- Failing check: line 184, `check("remote: main unchanged (7a138be)", heads.get("main") == MAIN, ...)`, which runs only with `--remote`.
- Re-run from a fresh anonymous clone (Stage 17 baseline): **39/40**. The only failure is this check, with actual main = `8d5794d`.

## 2. What it tests

| Property | Does the assertion test it? |
|---|---|
| The rev5 handoff and its evidence are unchanged (historical immutability) | **No.** That is tested by the manifest check and by "handoff branch head equals the checked-out commit", which still pass |
| rev4, rev3 and Stage 14 branches unchanged | No; separate checks, which still pass |
| **The current identity of the living branch `main`** | **Yes, and only that** |

- Main was changed after rev5 on the project owner's explicit requests: `8e4c908`, then `b662298` (fast-forward merge of the docs branch), then `8d5794d`.
- All three commits are documentation-only (Phase 2 audit).
- So the assertion fails on a legitimate state. It confuses "main has not changed since rev5" with "nothing rev5 depends on has changed".
- It was correct on the day rev5 was published, but it cannot survive any later documentation update. That is a verifier design defect, not tampering.

## 3. Corrected check (PROPOSED): `protected_refs_check.py`

| Rule | Treats as | Original assertion |
|---|---|---|
| rev5, rev4, rev3 and Stage 14 branches equal their pinned commits exactly | immutable history; any move is **PROTECTED_BRANCH_CHANGED** (FAIL) | the same rule (unchanged) |
| `7a138be` is still an ancestor of main | otherwise **HISTORY_REWRITTEN** (FAIL) | stricter but brittle (equality) |
| every path changed on main since `7a138be` is in the allow-list `README.md`, `EVIDENCE_INDEX.md`, `investors/*.md`, `verification/SHA256SUMS.txt` | otherwise **UNEXPECTED_MAIN_CHANGE** (FAIL) | any change fails |
| main `README.md` and `investors/README.md` carry the exact five-part status line | otherwise **STATUS_CHANGED** (FAIL) | not tested |
| none of the above | **MAIN_UNCHANGED** or **MAIN_DOCS_ONLY_UPDATE** (PASS) | PASS only when main is unchanged |

## 4. Tests (VERIFIED; `test_protected_refs.py`, synthetic repositories, no network)

| Scenario | Original | Corrected |
|---|---|---|
| S1 nothing changed | pass | PASS (MAIN_UNCHANGED) |
| S2 legitimate docs-only update on main | **fail** | **PASS** (MAIN_DOCS_ONLY_UPDATE) |
| S3 evidence file edited on main | fail | FAIL (UNEXPECTED_MAIN_CHANGE) |
| S4 new non-documentation file on main | fail | FAIL |
| S5 main history rewritten with identical content | fail | FAIL (HISTORY_REWRITTEN) |
| S6 rev4 branch moved | fail | FAIL (PROTECTED_BRANCH_CHANGED) |
| S7 docs-only commit that upgrades the status to "SECOND-ORDER RSI: SUPPORTED" | fail | FAIL (STATUS_CHANGED) |
| S8 `investors/README.md` deleted | fail | FAIL |
| S9 rev5 branch reset | fail | FAIL |
| S10 docs update that also edits evidence | fail | FAIL |

Result: **10/10 as expected** (`history/test_run2_PASS.json`).
- The first test run was **8/10** (`history/test_run1_FAIL_8of10_wrong_expectations_S6_S9.json`). The test wrongly expected the original verifier to pass S6 and S9; it fails both, because it pins those branches exactly.
- The expectations were corrected. The check itself was not changed.

## 5. Does it weaken any guarantee?

- **Unchanged:** every guarantee about rev5, rev4, rev3 and Stage 14 (exact pins, manifests).
- **Relaxed, deliberately and only here:** on `main`, allow-listed documentation files may change.
- **Added:** detection of history rewrites by ancestry, of evidence edits by path, and of status upgrades by content.
- **What the corrected check would miss that the original caught:** a documentation edit on main that keeps the status line but changes other wording (for example, overstating a result in prose). The original caught it only by failing on every edit. That scope is covered by the Stage 16 public-surface check (12 phrase checks) and the audit kit's C16, not by this check. **The relaxation is real and disclosed.**

## 6. Result on the real repository (VERIFIED from an anonymous clone; `history/real_state_anonymous_clone_main_8d5794d_PASS.json`)

- Corrected check: **PASS, MAIN_DOCS_ONLY_UPDATE**. Eight documentation paths changed since `7a138be`.
- Original rev5 verifier: **39/40**, unchanged and preserved (`experiments/stage_16_review/baseline/`, `experiments/stage_17/baseline/`).
- **This is not a 40/40 result.** The accurate statement is: 39 of the original checks pass, and the one failing check is replaced, in this separate branch, by a corrected check of different scope, which passes.

## 7. Addendum (2026-12-22, after publication at `b2748e3`): pinned allowance for the audit-badge workflow

On the project owner's request, main gained `.github/workflows/independent-audit.yml`. That workflow runs the independent audit kit for the README badge, in main commits `0f6f275` and `2354642`. The workflow file is not documentation, so the check as published at `b2748e3` correctly reported **FAIL (UNEXPECTED_MAIN_CHANGE)** against main `2354642` (`history/real_state_main_2354642_FAIL_before_workflow_allowance.json`).

**Change, made on the owner's explicit request:**
- That one path is now accepted on main **only if its git blob id is exactly `fb35c5b006a3b2422af5d53e3391f0aa9d3da354`**. This is the same pin used by the Stage 17 kit and `verify17.py` (Stage 17 branch `e09f8ef`).
- Any other content in that file, and any other non-documentation path, is still UNEXPECTED_MAIN_CHANGE.

**New scenarios** (`history/test_run3_PASS_13_scenarios_with_workflow_allowance.json`; **13/13 as expected**):

| Scenario | Original | Corrected |
|---|---|---|
| S11 audit workflow added with exactly its pinned content | fail | PASS (MAIN_DOCS_ONLY_UPDATE) |
| S12 audit workflow with altered content | fail | FAIL (UNEXPECTED_MAIN_CHANGE) |
| S13 a different workflow file added | fail | FAIL (UNEXPECTED_MAIN_CHANGE) |

**Real repository after the change:** PASS, MAIN_DOCS_ONLY_UPDATE, main `2354642` (`history/real_state_main_2354642_PASS_after_workflow_allowance.json`).
- The classification name is kept for compatibility. It now means "documentation-only, plus pinned-content files".
- **The relaxation is one file at one exact content, and it is disclosed.** Updating the workflow later will require updating the pin in all three places (this check, the kit and `verify17.py`). Until then, the check fails as it should.
- **The original rev5 verifier still gives 39/40.** This remains a different check of different scope, not a 40/40 result.

AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED · SECOND-ORDER RSI: NOT SUPPORTED · INDEPENDENT EXTERNAL REPLICATION: NOT ESTABLISHED
