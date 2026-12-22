# Stage 18 remediation register

REVIEW PROPOSAL — NOT FROZEN — NOT AUTHORIZED

AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED · SECOND-ORDER RSI: NOT SUPPORTED · INDEPENDENT EXTERNAL REPLICATION: NOT ESTABLISHED

Machine-readable: `REMEDIATION_REGISTER.json`. Nothing outside the Stage 18 branch was changed.

## F1: RSI-SO-1 published verdict SECOND_ORDER_RSI_PARTIALLY_SUPPORTED is not derivable from its preregistered rule

- **Original evidence:** cain42-hda1-stream-v2-rsi-evidence@192fc50: CAIN_SECOND_ORDER_RSI_PREREGISTRATION.json, CAIN_SECOND_ORDER_RSI_RESULTS.json
- **Owner:** HDA repository owner (cainstudio)
- **Correction:** Addendum F1_RSI_SO1_ADDENDUM.md; disposition NOT SUPPORTED; kit check C11 now evaluates all 5 preregistered conditions (Stage 17 kit evaluated 4); proposed annotation for the HDA README
- **Authorization required:** Annotating the HDA repository: owner's written authorization. The addendum on this branch needs none.
- **Tests:** remediation/F1_rso1_rule_check.py (standalone), kit C11 + C16, verify18
- **Disposition:** RESOLVED IN AUDIT RECORD (NOT SUPPORTED); HDA annotation PENDING AUTHORIZATION; kit flag stays

## F2: HDA reproduce.sh unusable by outsiders: private /root path, missing verifier path, scripts at wrong paths; running second_order_rsi.py as published starts a new study

- **Original evidence:** cain42-hda1-stream-v2-rsi-evidence@192fc50: CAIN_REPRODUCTION_PACKAGE/reproduce.sh (hash-locked)
- **Owner:** HDA repository owner (cainstudio)
- **Correction:** replay_rsi_so1.py (frozen seeds, no network, patch applied to a temporary copy); 160/160 rows identical from two fresh clones; VERIFY.py 5/5 from two clones; proposed patch adds REPRODUCE_PORTABLE.sh + errata, leaves reproduce.sh unchanged
- **Authorization required:** Adding files to the HDA repository: owner's written authorization
- **Tests:** hda_reproduction/replay_run_A.json, hda_reproduction/replay_run_B.json, hda_reproduction/VERIFY_PY_TWO_CLONES.json, verify18
- **Disposition:** REPLAY DEMONSTRATED (not independent); HDA patch PENDING AUTHORIZATION; kit flag C17 stays until the HDA repository changes

## F3: Wording of 'independent', 'external', 'reproduced', 'replicated', 'verified', 'validated' in public documents

- **Original evidence:** main@6c00de5 README/EVIDENCE_INDEX/investors; HDA README@192fc50; mission README@a36493c
- **Owner:** cain-42-rsi-x main (cainstudio); HDA and mission repository owner
- **Correction:** F3_TERMINOLOGY_AUDIT.json: 158 occurrences classified (147 accurate, 8 need a qualifier, 2 unverifiable, 1 inaccurate) with proposed wording
- **Authorization required:** Any edit to main, the HDA README or the mission README: owner's explicit authorization
- **Tests:** verify18 (register complete, nothing applied)
- **Disposition:** REGISTER COMPLETE; corrections PENDING AUTHORIZATION

## F4: Stage 13 freeze manifest (1fe732d) lists STAGE_13_STATUS.md, edited later at 4f87520 and 3f626d5

- **Original evidence:** cain-42-rsi-x@1fe732d experiments/stage_13/SHA256SUMS.txt
- **Owner:** cain-42-rsi-x (this project)
- **Correction:** Supplemental record independent_audit/registry/corrections/stage13_freeze_manifest_correction.json; original manifest preserved; kit C03 VERIFIES every post-freeze change is recorded and FAILS any unrecorded one
- **Authorization required:** None (supplemental record on the Stage 18 branch; the historical branch is not touched)
- **Tests:** kit C03, verify18
- **Disposition:** RESOLVED (supplemental record; original preserved)

## F5: Ten claims were integrity-only (L1)

- **Original evidence:** independent_audit/registry/claims.json at dd2822c
- **Owner:** cain-42-rsi-x (this project)
- **Correction:** Raw-data recalculation (kit C21) raised HDA1-CONF, S12-SO, RSIX-SOLVER, RSIX-SO, RSIX-COMPOUND to L2; S14-A5, RSIX-LINEAGE, RSIX-TRANSFER, RSIX-INVENTION, S15-PROP stay L1 with reasons
- **Authorization required:** None
- **Tests:** kit C21, kit C12, verify18
- **Disposition:** 5 UPGRADED TO L2; 5 RETAINED AT L1 (reasons recorded)

## F6: NEW in Stage 18: RSI-X g5_vs_g0 reports one-sided p = 0.0 with 5 paired seeds (minimum exact p is 1/32); the whole G0->G5 gain occurs at G1

- **Original evidence:** cain-42-rsi-x main: results/statistics/g5_vs_g0.json, generational_comparison_g0_g10.json
- **Owner:** cain-42-rsi-x main (cainstudio)
- **Correction:** Kit FLAG (C21); proposed wording for the evidence index: 'p reported as 0.0 is a resampling artefact; exact sign-flip p = 0.031'
- **Authorization required:** Editing main: owner's explicit authorization
- **Tests:** kit C21
- **Disposition:** FLAGGED; correction PENDING AUTHORIZATION
