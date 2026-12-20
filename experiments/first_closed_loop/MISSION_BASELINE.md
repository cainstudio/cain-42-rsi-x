# FIRST CLOSED LOOP — Phase A Baseline (Documentation Only)

**Date:** 2026-12-20 | **Status:** ARCHITECTURE_ONLY / NOT EXECUTED  
**Repo:** cainstudio/cain-42-rsi-x | **Parent:** main @ f988c64a53a5eb7a889e51b28d03ff35df29a4c9

## Verified baseline (reconciled)
- 4F.6 fail-closed increment: `a1d50bd` (campaign4f3-universal-execution-boundary-2026-12-20) — fail-closed default for all modes in `experiments/campaign4f3/execution_boundary.py`; 8 runners integrated+syntax-ok; 0 disabled fail-closed.
- 4F.6 audit line: `7eed17b2c030070ff283497111648bd0b6732afc` (campaign4f6-fail-closed-runner-enforcement-audit-2026-12-20) — runners present, NO 4F.3 guard markers (diverged/base difference).
- 4F.7A inventory: `c1ee713d5c2778528f9502f102f900d4e193ba6a` — static scan: 17 compute/entry paths, 22 state-mutation/mixed paths, 3 unresolved (dynamic/import-callable/CI). PARTIAL.
- 4F.7B static audit: `08b0659bd3dfff71f1de24c961919b8ebc665164` / `b8e9569...` — dynamic/CI/import-callable signals documented; NO runtime bypass tests. PARTIAL/BLOCKED.
- 4F.7C Phase 1 reconciliation: `8d16557a3af99b8cbf06c9b7aeda547c25e9bf1f` — guard markers present on c1ee713/08b0659/b8e9569; absent on 7eed17b; files missing at a1d50bd ref (different base). CANONICAL_BASELINE_NOT_ESTABLISHED for universal enforcement.
- C4D-FRESH prereg frozen: `cf4c734...` SHA `e1222f77...` (NOT EXECUTED).

## Runtime evidence (limited)
- Gate component: 9/9 PASS (`experiments/campaign4f1/tests/test_authorization_gate.py`).
- Block proofs (pre-exec): `run_rsix.py` and `run_campaign4_dev_pilot.py` reject missing auth (fail-closed). 
- NOT proven: universal enforcement, operation-level auth inside imported functions, state-transition auth, subprocess/nested isolation, atomic durable consume, external key custody.

## Gaps
- ~15 known unprotected paths; 0 disabled fail-closed; unknown paths possible.
- No promotion/inheritance/memory/evidence-registry state-mutation guards.
- No atomic durable authorization consumption / replay ledger.
- No operational external key custody / independent approval.
- No independent security review / no external replication.

No scientific experiments executed. No holdouts accessed. No promotions.
