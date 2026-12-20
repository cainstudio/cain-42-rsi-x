# RSI-X Evolution Phase 3 (IMPROVER-CMP-1 Draft) — Local, 2026-12-20

**Status:** DRAFT / DEV-ONLY. NOT CONFIRMATORY. No push. No credentials used. No LSD access.

## Preserved baselines
- Phase 1: `../rsix_evolution_2026-12-20/` (manifest ok n=17, reverified)
- Phase 2: `../rsix_evolution_2026-12-20_phase2/` (manifest ok n=7, v2 improver 15/15 PASS)

## Deliverables
- `preregistration/IMPROVER_CMP_1_PREREGISTRATION.md` (DRAFT_NOT_FROZEN)
- `preregistration/IMPROVER_CMP_1_PREREGISTRATION.json` (DRAFT_NOT_FROZEN)
- `experiments/improver_cmp1_dev_harness.py` (dev-only harness; ablation arms A-E)
- `experiments/improver_cmp1_dev_results.json` (dev run output)

## Dev harness result (known-failure controls only)
Arms: A v1 frozen, B v2 full, C v2 no-memory, D v2 no-transfer-first, E v2 no-uncertainty.
Budget=2, 4 candidates (2 known-bad PGATE1 variants + 2 novel placeholders), 4 real pgate1 pilot rejection decisions.

Observed (dev-only):
- Wasted budget on known-bad candidate: A=1, B=0, C=1 (no memory), D=0, E=0. => M1 FailureMemory prevents known-bad budget waste on this fixed set.
- Mean first-fail cost: 1.0 for all arms on these decisions (transfer-first gave no additional gain because first failure was already early). Honest negative/neutral ablation signal for M2 on this set.
- Uncertainty flagging not exercised by this metric.

## What this does NOT establish
- No confirmatory improver improvement.
- No unseen candidate pool / held-out tasks.
- No world-runs, no matched compute on actual experiments.
- No transfer/OOD/generalization evidence.
- No false-acceptance/regression measurement on real promotions.
- No independent replication.

## Verdicts (unchanged)
- TASK IMPROVEMENT: NOT ESTABLISHED
- IMPROVER IMPROVEMENT: NOT ESTABLISHED
- RECURSIVE IMPROVEMENT: NOT ESTABLISHED
- TRANSFER: NOT ESTABLISHED
- INDEPENDENT REPLICATION: NOT ESTABLISHED
- BOUNDED RSI: NOT ESTABLISHED

## Next required step
Freeze IMPROVER-CMP-1 prereg only after: defining credible unseen candidate pool + generation protocol, fixing seed allocation (dev/confirmatory disjoint), fixing max world-runs/compute budget, hashing prereg, and confirming evaluator integrity. Then run dev power check; only then confirmatory.
