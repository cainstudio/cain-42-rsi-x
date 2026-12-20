# Autonomous Loop Architecture (Bounded, Authorized) — ARCHITECTURE_ONLY

## Loop (authorized campaign only)
OBSERVE (frozen objective + fresh tasks) -> IDENTIFY (measured weaknesses) -> HYPOTHESIZE (falsifiable) -> DESIGN (experiment) -> IMPLEMENT (authorized scope) -> TEST (controlled, matched budget) -> EVALUATE (independent evaluator) -> SELECT (prespecified criteria) -> INHERIT (validated only) -> IMPROVE THE IMPROVER (measured) -> REPEAT.

## Autonomy boundary
- Autonomous inside a pre-authorized, frozen campaign: candidate generation/selection, experiment decisions, retain/reject per criteria, logging.
- Human/external approval required: initial authorization, permission/resource-limit changes, safety/governance changes, confirmatory execution, promotion to public claim.
- System must NEVER self-authorize, raise limits, modify sealed eval criteria, disable verifier, or rewrite auth history.

## Safety gates
- Canonical fail-closed auth at operation boundary (not CLI only).
- State-mutation auth for promotion/inheritance/memory/evidence-registry.
- Atomic single-use auth consumption + revocation/expiry.
- Resource ceilings, sandbox, emergency stop, rollback to last verified generation.
- Immutable append-only evidence ledger + hashes.

## Status
Architecture only. Not implemented as a running autonomous loop. Execution blocked until security prerequisites pass.
