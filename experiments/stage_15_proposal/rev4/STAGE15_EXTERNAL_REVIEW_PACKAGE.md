# Stage 15 rev4: external scientific review package (blocker X3)

**REVIEW PROPOSAL — NOT FROZEN — NOT AUTHORIZED.**

Status words: **VERIFIED** · **PROPOSED** · **OPEN** · **NOT TESTABLE** · **NOT AUTHORIZED** (defined in `STAGE15_BLOCKER_REGISTER.md`).

**Status: OPEN. No external human has reviewed this package.** The review log in §5 is empty. The internal audits (rev3 `../rev3/14_AUDIT_rev3.md`, rev4 `STAGE15_INDEPENDENT_STATISTICAL_AUDIT.md`) were done by the AI system that wrote the proposal; they are not external review.

Repository: `cainstudio/cain-42-rsi-x`. Branch for this package: `campaign-governed-rsi-stage15-rev4-review-2026-12-22`, built on rev3 review head `111107e`.

## 1. Contents

| Item | Where |
|---|---|
| Stage 14 findings (why improvement stops after one cycle; library counterfactual; proposal-randomness confounder) | `experiments/stage_14/STAGE_14_DIAGNOSTIC_REPORT.md`, `experiments/stage_14/STAGE_14_STATUS.md`, `experiments/stage_14/VERIFICATION.md` |
| Stage 15 rev3 protocol | `../rev3/02_STAGE_15_PREREG_PROPOSAL_rev3.md`, `../rev3/03_HYPOTHESIS_TEST_MATRIX.md`, `../rev3/04_STATISTICAL_ANALYSIS_PLAN.md` |
| Raw-data schemas | §2 below |
| Statistical assumptions | `../rev3/09_POWER_ANALYSIS_rev3.md` §0; this package §3 |
| Power calculations | `../rev3/power15_rev3.py`; independent recomputation `stat_audit15_rev4.py` and `STAGE15_INDEPENDENT_STATISTICAL_AUDIT.md` |
| Threshold derivations | `../rev3/10_DONOR_THRESHOLD.md`, `../rev3/donor_threshold15.py`; sensitivity `STAGE15_THRESHOLD_CREDIT_SIGNATURE_ANALYSES.md` §1 |
| Failure history | `../rev3_audit_history/` (failed numerical run 1, original audit script); `../rev2/08_AUDIT_2026-12-22.md`; Stage 13 interruption disclosure; Stage 12 invalid placebo; finding E0 |
| Known limitations | `../rev3/06_UNRESOLVED_METHODOLOGICAL_RISKS.md`; `STAGE15_BLOCKER_REGISTER.md` |
| Proposed decision rules | `STAGE15_DECISION_RULE_COMPARISON.md` |
| Gate calibration, pilot, custody, operator | `STAGE15_GATE_CALIBRATION_PROTOCOL.md`, `STAGE15_PILOT_PROTOCOL.md`, `STAGE15_SEALED_DOMAIN_CUSTODY.md`, `STAGE15_OPERATOR_REQUIREMENTS.md` |
| Independent reproduction instructions | §4 below |

## 2. Raw-data schemas

**Stage 14 counterfactual rows** (`experiments/stage_14/data/cf14/cf14_rows.jsonl`, 96 rows), one per lineage:
`{variant: C_REPRO|C_SCR|C_EMPTY, rep: int, compute_runs: int, start_library_size: int, repro_hash_match: [bool x8], gens: [{g, retained: bool, confirm_gain?: float, library_size, uses_inherited_prim?: bool, weakness: "DOMAIN/mode"}]}`.
Derived quantities used for Stage 15 planning: cumulative confirmed gain = Σ max(0, confirm_gain) over retained generations; confirmed retains = count of retained generations with confirm_gain > 0.

**Stage 13 lineage states** (`experiments/stage_13/evidence/main_1fe732d/lineages/<phase>/<arm>/rep<k>/G<g>.json` and `…/FINAL.json`):
`{arm, generation, hash, phase, prev_hash, rep, record, state: {elites, incumbent, lib_origin, library: {name: expr}, meta: {op, mode_op, mode_target, mode_feat, mode_binop, global_feat, global_binop, prim_credit, ...}, modes_improved, weaknesses_improved}}`. Expressions are nested lists `[op, child, ...]`, `["f", feature]`, `["c", const]`, `["L", primitive]`.

**Stage 15 confirmatory rows (proposed; no data exist):** one row per lineage × generation with replicate, cell, generation, compute used (must equal 1,648), retained, truth gain (paired, 400 runs, common random numbers), truth-confirmed (gain > 0.02), ledger hash; one row per donor with D(θ); recipient rows as above plus donor id and arm.

## 3. Assumptions the reviewer should test

1. Stage 14 paired SDs (G = 8, library on, confirm suite) are usable proxies for Stage 15 (G = 12, factors A–C, truth suite, sealed domains). rev4 found the retain SD under Stage 15's δ = 0.02 rule is smaller (≤ 0.568 vs 0.878).
2. Normal-theory t tests are adequate for sparse count endpoints (IR, Q2).
3. Cells sharing a replicate or donor are otherwise independent; intra-lineage correlation of gate outcomes is unknown (relevant to X6).
4. Linear dose-response over α ∈ {0, 0.25, 0.5, 1} (H7).
5. Hop-2 variance equals hop-1 (H8; no data).

## 4. Independent reproduction instructions

```bash
git clone --branch campaign-governed-rsi-stage15-rev4-review-2026-12-22 https://github.com/cainstudio/cain-42-rsi-x.git
cd cain-42-rsi-x
python3 -I -B experiments/stage_15_proposal/rev4/verify15_rev4.py .      # rev4 checks (about 10 minutes)
python3 -I -B experiments/stage_15_proposal/rev3/verify15_rev3.py .      # rev3 checks (about 8 minutes)
```
Python 3 standard library only. Each analysis script can also be run on its own; its recorded output must match byte for byte.

## 5. Questions for the reviewer

| # | Question |
|---|---|
| Q1 | Which SUPPORTED rule (A, B, C-strict, C-lenient) best matches the claims Stage 15 wants to make? (X4) |
| Q2 | Is per-family error control acceptable, or must control be programme-wide? (X14) |
| Q3 | Worst-case imputation plus complete-case, or a tipping-point analysis? (X15) |
| Q4 | Raise n for H2b and H5, or demote them? (X16) |
| Q5 | Is twinning only 2 of 8 Part I cells enough to estimate proposal-seed variance? (X9) |
| Q6 | Is the gate-calibration design (one null generation per lineage, or m ≤ 5 with a design-effect bound) adequate? (X6) |
| Q7 | Is the external-pilot variance rule acceptable, and is m ≥ 40 enough? (X5) |
| Q8 | Which detection convention should define τ? (X11) |
| Q9 | Is the 32-probe rank signature adequate for the overlap rule, and is 0.95 the right cut? (X13) |
| Q10 | Is zero credit for multi-step mutations the right causal choice? (X12) |
| Q11 | Are the Stage 14 variance proxies usable at all for sealed-domain retains? |
| Q12 | Anything else that would make a positive or negative result uninterpretable. |

## 6. Review log

| Date | Reviewer | Question or objection | Response | Resolved? |
|---|---|---|---|---|
| — | — | **No external review has taken place.** | — | — |

Reviewer requirements: did not author or implement any part of Stage 15; discloses conflicts; the report is published unedited, with the authors' responses beside it.

AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED · SECOND-ORDER RSI: NOT SUPPORTED · INDEPENDENT EXTERNAL REPLICATION: NOT ESTABLISHED
