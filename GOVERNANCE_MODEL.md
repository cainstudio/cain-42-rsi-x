# RSI-X Governance Model (actual vs target)

## Since Stage 20.31
Execution and adoption each need their own registered one-time approval in one durable ledger. Adoption is one transaction bound to two verified receipts. [Specification](evidence/rsix/stage20/STAGE20_31_TRANSACTION_SPEC.md) · [entry points](evidence/rsix/stage20/STAGE20_31_ENTRYPOINT_INVENTORY.md). The controls below still apply as well.

## Actual implemented governance (this repo)
The current system is a local research harness with **local adoption invariants**, not a CAIN-authorized MCPGate-governed production loop.

Implemented controls:
- **Mechanism adoption rule** (`run_rsix.py`): adopted mechanism must be incumbent or evaluated best candidate; adoption requires holdout improvement (`best_hold > parent_hold`).
- **Policy adoption rule**: adopted policy must be parent or best meta candidate; adoption requires independent meta-hold yield improvement; discovery/eval budgets must remain equal.
- **Program validation before adoption**: adopted program mechanisms must pass sandbox validation.
- **Isolation gate**: hardened profile requires bwrap; missing bwrap fails closed (no execution under claimed hardened profile).
- **Evidence binding**: execution receipts bind candidate/task/policy/isolation/result hashes; verifier rejects tampered receipts.

## Target governance demanded by directive (gap)
The directive's target loop is:
`AGENT PROPOSAL → CANDIDATE IDENTITY → CAIN GOVERNANCE → AUTHORIZATION → MCPGATE ENFORCEMENT → ISOLATED EXECUTION → EVALUATION → INDEPENDENT VERIFICATION → GOVERNED ADOPTION OR REJECTION → GENERATIONAL LINEAGE → RECEIPT CREATION → CLAWX EVIDENCE PRESERVATION`.

### Gap status
| Target component | Status | Evidence / note |
|---|---|---|
| Agent proposal identity object | PARTIAL | candidate IDs/hashes exist; no signed proposal actor |
| CAIN governance service | NOT IMPLEMENTED | no CAIN component in repo |
| Authorization object / one-time approvals | IMPLEMENTED locally; self-approved in development, signed by a pinned key in production | `improver/governance/authorization.py` |
| MCPGate enforcement | NOT IMPLEMENTED | no MCPGate integration point |
| Isolated execution | IMPLEMENTED (local) | bwrap+seccomp+rlimits+AST sandbox; host limits disclosed |
| Independent verification | PARTIAL | offline verifier + receipt verifier; same-repo verifier, not external |
| Governed adoption/rejection | IMPLEMENTED locally (Stage 20.31), no external authorizer yet | one transaction, `commit_adoption` |
| Generational lineage | IMPLEMENTED (experiment artifacts) | G0-G5 lineage manifests in evidence bundle |
| Receipt creation | IMPLEMENTED | hash-bound receipts + verifier; local-dev signature only |
| CLAWX evidence preservation | NOT IMPLEMENTED | no CLAWX integration in repo |

## Safety invariant (enforced locally)
- No program candidate executes under hardened profile when required isolation is unavailable (fail closed).
- No adoption integrity violation passes `_assert_adoption_integrity`.
- Invalid/tampered receipts fail verification.

## Explicit non-claim
This repository does **not** demonstrate CAIN-authorized, MCPGate-enforced, externally attested autonomous self-modification. The current governance is local, code-enforced, and auditable only to the extent of published artifacts/tests.
