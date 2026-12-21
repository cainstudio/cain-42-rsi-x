# Stage 13 status

**AGI: NOT ESTABLISHED · FULL RSI CLOSURE: NOT ESTABLISHED · REPEATABLE SECOND-ORDER RSI: NOT ESTABLISHED (preregistered test: negative)**

## Done before the confirmatory run

1. **Stage 12 published and verified.**
   - Branch `campaign-governed-rsi-stage12-2026-12-21` pushed at `9efed0e8d12cb24c92a90a7b8de5823f2b3c34a2`; the remote SHA was confirmed.
   - The corrected verification procedure passes from a fresh anonymous clone (`evidence/stage12_corrected_verification/`).
   - The original 14/15 verifier result is preserved unchanged.
2. **Plateau diagnosis** (exploratory): `diagnostics/DIAGNOSIS.md`.
3. **Preregistered design** (`prereg/PREREGISTRATION.json`):
   - six paired Phase B conditions A–F × 32 lineages × 8 generations, on unseen domains with the task solution reset;
   - an uncontaminated scrambled placebo with a fail-closed contamination audit;
   - primary endpoint: successful improvement cycles per lineage, with every cycle confirmed on untouched tests;
   - primary comparison: A (full inheritance) vs D (no inheritance, adaptive);
   - Holm-corrected secondaries;
   - repeatability, functional-ablation, gate-calibration and governance criteria.
4. **Runner** `run13.py`, forked from the Stage 12 runner. It refuses a dirty tree before creating any output.
5. **Independent verifier** `verifier/verify13.py`.
6. **Smoke run:** the full pipeline and the verifier (17/17) pass on a tiny configuration. Not evidence.

## Interruption and recovery (2026-12-21)

- The confirmatory run was interrupted at 18:27:08Z: the launching session ended when the operator's device lost power.
- At that point Phase A was complete and ledgered (32 lineages, 256 generations), and Phase B had 743 of 1,536 generations checkpointed (not yet ledgered).
- A read-only audit established that resuming is safe.
- The run is resumed with `recovery/resume13.py`, which applies the preregistered checkpoint-resume rule:
  - nothing is re-executed;
  - no hypothesis or analysis changes.
- Full disclosure, including a ledger accounting-latency governance finding: `recovery/DEVIATION_D1_INTERRUPTION_RECOVERY.md`.

## Confirmatory results (2026-12-21, run `main_1fe732d`; full report: `evidence/main_1fe732d/REPORT.md`)

- **Verdict:** `repeatable_second_order_rsi_established = false`. 3/9 acceptance criteria pass.
- **P1** (A full inheritance vs D no inheritance): mean difference **0.000** successful cycles per lineage (95% lower bound −0.219, p = 0.538). NOT SUPPORTED.
- **S1–S5:** all NOT SUPPORTED after Holm correction. Library only vs none (S3) is +0.156, p = 0.162.
- **S6** (unseen-domain transfer vs best fixed baseline): **+0.040**, p < 0.0001. SUPPORTED. This is first-order improvement.
- **R1:** 7/32 lineages had ≥ 2 successful cycles (needs ≥ 50%). NOT SUPPORTED.
- **F1:** 53/61 inherited primitive references are functional. SUPPORTED. But the scrambled placebo's primitives were functional too (12/16), so "functional" does not mean "valuable".
- **G1:** the Phase B gate false-retain rate is 8.5% (upper bound 12.5%, limits 5% / 8.5%). NOT SUPPORTED.
- **K1** governance: SUPPORTED.
- **Ledger:** 1,792/1,792 generations, 224 lineages, 2,998,272/2,998,272 oracle runs, closed and reconciled.
- **Independent verifier from a fresh anonymous clone: PASS 18/18.**
- The interruption and resume are disclosed in `recovery/DEVIATION_D1_INTERRUPTION_RECOVERY.md`, together with the unledgered-compute governance finding.
- The freeze manifest `SHA256SUMS.txt` matches 16/16 at `1fe732d`. Its `STAGE_13_STATUS.md` entry no longer matches, because this status file was later updated. All code entries still match.

## Next (not started)

The plateau holds under every inheritance condition. Raising the rate of later cycles needs changes to the search, not to inheritance:

- fix candidate exhaustion and the ~40% clone waste;
- calibrate the Phase B gate;
- ledger each generation individually.

## Pending at freeze (now done)

- The confirmatory run (authorized by an Ed25519 grant bound to the preregistration hash).
- Independent verification from a fresh clone.
- Publication of the results.
