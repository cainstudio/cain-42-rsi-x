# Campaign 4D Research Controller Spec

## Purpose
Machine-checkable state transitions for experiments. Fail closed.

## States
DRAFT, READY_FOR_DEVELOPMENT, DEVELOPMENT_RUNNING, DEVELOPMENT_COMPLETE, REDESIGN_REQUIRED, READY_FOR_FREEZE, FROZEN, AWAITING_AUTHORIZATION, CONFIRMATORY_RUNNING, CONFIRMATORY_COMPLETE, VERIFIED, PUBLISHED, BLOCKED, REJECTED.

## Transition rules (enforced by controller)
- VERIFIED requires verifier_passed==true and artifacts_present==true.
- PUBLISHED requires VERIFIED and remote_verified==true.
- CONFIRMATORY_RUNNING requires FROZEN and authorization==true and compute_budget_confirmed==true.
- Promotion/stronger claim requires prereg_frozen + gate_validated + power_ok + transfer_ok + no_regressions + verifier_passed.
- Any missing evidence => no transition (fail closed).

## CLI
`python3 RESEARCH_CONTROLLER.py validate --registry EXPERIMENT_STATE_REGISTRY.json --evidence EVIDENCE_GRAPH.json`
