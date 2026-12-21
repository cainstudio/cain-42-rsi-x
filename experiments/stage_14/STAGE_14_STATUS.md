# Stage 14 status

**STAGE 14: COMPLETE (diagnostic stage; not a positive scientific result).** All results exploratory. Main report: `STAGE_14_DIAGNOSTIC_REPORT.md`.

## Reproduce

```bash
git clone https://github.com/cainstudio/cain-42-rsi-x && cd cain-42-rsi-x
git checkout campaign-governed-rsi-stage14-2026-12-21
sha256sum -c experiments/stage_14/EVIDENCE_SHA256SUMS.txt
python3 -I experiments/stage_14/verifier/verify14_diag.py . --reexec 6 --with-transfer --with-tests
```

**Re-running the experiments themselves** (not needed for verification; about 1 hour each on 6 to 8 cores):

```bash
python3 -I experiments/stage_14/diagnostics/replay14_diag.py experiments/stage_13 experiments/stage_13/evidence/main_1fe732d OUT.jsonl --reps 0,1,2,3,4,5,6,7 --workers 6
python3 -I experiments/stage_14/diagnostics/cf14_library.py experiments/stage_13 experiments/stage_13/evidence/main_1fe732d OUT --variants C_REPRO,C_SCR,C_EMPTY --reps 0-31 --workers 6
```

Python 3 standard library only. Stage 13 code and evidence are used read-only.

## Inventory

| Path | What |
|---|---|
| `STAGE_14_DIAGNOSTIC_REPORT.md` | report, sections A–I, E1–E6, L1–L3, central RSI question |
| `diagnostics/DIAGNOSTIC_ANALYSIS_PLAN.md` | decision rules, written before the full data |
| `diagnostics/replay14_diag.py`, `analyze14_replay.py` | truth-scored replay and its analysis |
| `diagnostics/verdicts14.py`, `audit14_verdicts.py` | E1–E6 verdicts and their independent audit |
| `diagnostics/cf14_library.py`, `analyze14_cf.py`, `lverdicts14.py` | library counterfactual, analysis (rev 2) and L verdicts |
| `diagnostics/analyze14_cf.v0_original.py`, `validation/*.rev*.py` | every superseded version |
| `diagnostics/test_analyze14_cf.py`, `validation/TEST_RUN*.json` | validation suite and all runs (run 1 FAILED, preserved) |
| `diagnostics/ANALYZE14_CF_CHANGES.md` | every code and test correction |
| `diagnostics/plateau14_records.py`, `D14A_RECORDS.json` | statistics from published Stage 13 records |
| `diagnostics/D14*.json` | published results |
| `data/replay_*.jsonl`, `data/cf14/` | raw data: 384 replay rows; 96 counterfactual rows and 768 checkpoints |
| `verifier/verify14_diag.py` | offline verifier |
| `EVIDENCE_SHA256SUMS.txt` | manifest |
| `../stage_15_proposal/STAGE_15_PREREG_PROPOSAL.md` | Stage 15 proposal: **not frozen, not granted, not executed** |

## Failures and exclusions (all preserved)

- Validation run 1: 26/28. The analysis crashed on malformed rows with `--allow-incomplete` (fixed in C8).
- Test T4b used a non-exact quantile comparator; it was corrected to the stricter exact CDF quantiles.
- Verdict-audit revision 0 had a NaN comparison bug.
- Analysis v0 silently dropped missing replicates (C3) and divided by zero at n = 1 (C2).
- Exclusions: none. 384/384 replay generations and 96/96 counterfactual lineages are analysed.
- Replay scope: replicates 0–7 only (CPU budget, planned in advance). Replicates 8–31 are not replayed.

## Final acceptance gate (9 requirements)

| # | Requirement | Status |
|---|---|---|
| 1 | Both experiments finished or documented as blocked | PASS: replay 384/384 (0 mismatches), counterfactual 96/96 (exit code 0) |
| 2 | All replicates accounted for | PASS: replay 8/8 planned replicates; counterfactual 32/32 × 3, 0 missing, 0 quarantined |
| 3 | Every preregistered decision rule evaluated | PASS: E1–E6 and L1–L3 (primary and secondary) |
| 4 | Six explanations receive evidence-based verdicts | PASS: E1–E4 UNRESOLVED, E5 SUPPORTED (descriptive), E6 PARTIALLY SUPPORTED |
| 5 | Inheritance counterfactual analysed | PASS: L1–L3 all UNRESOLVED |
| 6 | Stage 13 randomness confounder addressed | PASS: proven to be the only A/A difference (T8e); shared-tag repair removes it; residual between-condition variance quantified and fed into Stage 15 power |
| 7 | Next decisive experiment preregistered | PASS **as a proposal**: complete preregistration drafted and published for review. Freezing and granting are left to human review, as instructed. |
| 8 | All evidence published and independently verifiable | PASS: see `VERIFICATION.md` |
| 9 | Fresh anonymous clone reproduces offline verification | PASS: 19/19 (runs 1 and 3); one manifest failure preserved; see `VERIFICATION.md` |

## Status

- AGI: NOT ESTABLISHED.
- RSI: EXPERIMENTAL.
- LEVEL E: NOT ESTABLISHED.
- Second-order RSI: NOT SUPPORTED.
- Stage 15: PROPOSED, AWAITING HUMAN REVIEW. NO AUTHORIZATION → NO EXECUTION.
