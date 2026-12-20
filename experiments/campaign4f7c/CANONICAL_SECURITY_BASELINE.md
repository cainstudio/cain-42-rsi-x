# Campaign 4F.7C Canonical Security Baseline

## Lineage reconciliation
- `7eed17b` (C4F.6 audit line): has fail_closed_guard.py and 8 known runners wired; 8/8 direct-invocation block tests PASS.
- `c1ee713` / `08b0659` (4F.7A/4F.7B remote line): no runner guards present.
- `a1d50bd`: not found.

**Canonical security baseline:** `7eed17b2c030070ff283497111648bd0b6732afc`.

## Phase 2-4 status (honest)
- Operation-level authorization inside imported callable functions: **NOT IMPLEMENTED** (guards are in `__main__` / entry blocks; import-callable `main()` bypass remains possible).
- State-mutation/promotion/inheritance/memory/evidence-registry gating: **NOT IMPLEMENTED**.
- Subprocess/atomic durable consumption/external key custody: **BLOCKED**.
- Standalone offline verifier for this phase: **NOT IMPLEMENTED**.

Verdict: PARTIAL/BLOCKED. No universal enforcement claim.
