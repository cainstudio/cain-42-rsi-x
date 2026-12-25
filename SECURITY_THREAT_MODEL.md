# RSI-X Security Threat Model (baseline-honest)

## Scope
This document describes the **actual** threat model for the existing RSI-X research harness in this repository (branch `audit/stage20.14-local-hardening`, evolved on `rsix-max-evolution-2026-12-25`). It is not a claim of production-grade isolation or external trust.

## Assets
- Candidate mechanism code (`kind=program`) and its provenance.
- Evaluation tasks/suites and their integrity (dev/hold/sealed/transfer).
- Adoption decisions (mechanism/policy adoption) and generation lineage.
- Execution receipts and verification artifacts (`verification/SHA256SUMS.txt`, manifests, claim registry).
- Worker/evaluator execution environment and host integrity.

## Trust boundaries
1. **Untrusted candidate code** (invented program) — may be malicious or buggy.
2. **Sandbox/worker boundary** — validates + executes candidate in restricted process/container.
3. **Evaluator/orchestrator** — trusted local code in this repo; can be wrong or compromised.
4. **Evidence/receipt verifier** — should not trust evaluator output; verifies hash-bound receipts/manifests.
5. **Host/kernel** — trusted computing base for namespace/seccomp/resource enforcement; not attested here.

## Primary threats and required behavior
| Threat | Expected control | Status |
|---|---|---|
| Candidate escapes sandbox via Python builtins/reflection/import | AST allowlist + no ambient builtins + restricted globals | IMPLEMENTED/TESTED (adversarial tests) |
| Candidate exfiltrates via network | bwrap `--unshare-net` in hardened profile; seccomp deny socket/connect/bind | IMPLEMENTED (runtime-dependent); not a host-proof claim |
| Candidate runs shell/exec | no exec builtins; seccomp denies execve/fork/clone variants (deny-list) | IMPLEMENTED (defense-in-depth) |
| Candidate infinite loop / resource exhaustion | wall-clock timeout, RLIMIT_CPU/AS/FSIZE/NOFILE/NPROC/CORE, budget cap | IMPLEMENTED/TESTED (timeout probe) |
| Missing bwrap silently downgrades isolation | fail closed when required profile is hardened | IMPLEMENTED/TESTED |
| Receipt tampering / field substitution | canonical SHA256 hash binding + verifier recomputation | IMPLEMENTED/TESTED |
| False isolation claim in receipt | verifier checks profile satisfaction + controls consistency | IMPLEMENTED/TESTED |
| Replay/duplicate receipt acceptance as new truth | receipt_id/hash recorded; a local ledger refuses duplicates since Stage 20.26; no global one | PARTIAL (detection primitives only) |
| Self-authorization / unauthorized adoption | separate one-time approvals for execution and adoption; signed by a pinned key in production | IMPLEMENTED/TESTED locally; development mode approves itself; no CAIN/MCPGate service |
| Crash or competing processes during adoption | one transaction, compare-and-swap on the parent, recovery | IMPLEMENTED/TESTED ([matrix](evidence/rsix/stage20/STAGE20_31_PROCESS_AND_CRASH_MATRIX.md)) |
| Ledger file replaced, or an older copy put back | compare the history head with a copy kept elsewhere | PARTIAL: detection only, and only with that copy |
| Candidate learns the answers | answers stay in the parent process | IMPLEMENTED/TESTED |
| Program code in the same Python process bypasses the ledger | none possible inside one process; the ledger refuses the result | ACCEPTED LIMIT |
| Evaluator compromise | verifier checks evidence hashes; no independent signed attestation/trust anchor | PARTIAL |
| Host/kernel compromise | out of scope | NOT MITIGATED |

## Known limitations (explicit)
- Seccomp filter is a **deny-list** (defense-in-depth), not a strict allow-list.
- bwrap namespace isolation is not a formally verified host security boundary.
- Receipt signatures are local-dev HMAC only when `RSIX_RECEIPT_SIGNING_KEY` is explicitly provided; **not** an external trust anchor.
- No CAIN governance service, no MCPGate enforcement point, no ClawX evidence-preservation integration is implemented in this repo.
- No independent external audit/replication is established by this change.
