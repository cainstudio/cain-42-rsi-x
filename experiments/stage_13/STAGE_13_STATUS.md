# Stage 13 status

**AGI: NOT ESTABLISHED · FULL RSI CLOSURE: NOT ESTABLISHED · REPEATABLE SECOND-ORDER RSI: NOT ESTABLISHED (experiment pending)**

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

## Pending

- The confirmatory run (authorized by an Ed25519 grant bound to the preregistration hash).
- Independent verification from a fresh clone.
- Publication of the results.
