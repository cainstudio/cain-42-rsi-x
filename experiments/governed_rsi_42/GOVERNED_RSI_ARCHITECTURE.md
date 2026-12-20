# Governed RSI Architecture (Stage 1)

Baseline: campaign4f13-trust-boundary-hardening-audit-2026-12-20 @ 979518a587b7a411afd2927221d181af8c5d420f

## Lifecycle
OBSERVE → DISCOVER → HYPOTHESIZE → PRIORITIZE → INVENT → IMPLEMENT → EVALUATE → RETAIN/REJECT → INHERIT → IMPROVE THE IMPROVER → REPEAT

## Mapping to existing components
- OBSERVE/EVALUATE: `improver/evaluation_engine/evaluator.py`, run_rsix evaluation loops (IMPLEMENTED_AND_TESTED).
- DISCOVER/HYPOTHESIZE/PRIORITIZE: no explicit autonomous component; implicit in scripted search (PARTIAL/MISSING).
- INVENT: `improver/invention_engine/invent.py`, candidate generation (IMPLEMENTED_AND_TESTED, bounded).
- IMPLEMENT: in-process candidate objects/code strings (PARTIAL).
- RETAIN/REJECT: holdout/meta gates in `run_generation` (IMPLEMENTED_AND_TESTED).
- INHERIT: generation config/lineage writes (PARTIALLY_IMPLEMENTED).
- IMPROVE THE IMPROVER: policy self-modification (IMPLEMENTED_NOT_INTEGRATED/NOT VALIDATED).
- REPEAT: scripted fixed generations (PARTIAL; not autonomous next-cycle selection).

## Governance boundary (required)
Proposal → Authorization → Execution → Verification must be distinct. No self-authorization. No unguarded mutation. No promotion without preregistered gate pass.
