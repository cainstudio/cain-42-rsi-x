# Security Requirements (Prerequisite to any autonomous execution)

- Operation-level authorization (not CLI-only) for compute, promotion, inheritance, memory/evidence writes, state transitions.
- Fail-closed on missing/malformed/expired/revoked/mismatched auth.
- Atomic durable single-use authorization consumption; replay resistance.
- Subprocess/worker/import-callable enforcement; no bypass path.
- External key custody + independent approval (human/governance) for protected actions.
- Resource ceilings, process isolation, filesystem permissions.
- Tamper-evident append-only audit log.
- Emergency stop + rollback.
- Standalone offline verifier.
- Independent adversarial review.

Current state: NOT SATISFIED (see BLOCKER_REGISTER.json, 4F.6/4F.7C evidence).
