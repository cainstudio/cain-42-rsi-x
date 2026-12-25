# RSI-X Security Controls (actual)

## Execution sandbox (candidate program path)
- **Static AST validation** (`improver/invention_engine/sandbox.py`): deny-by-default node allowlist; imports/async/try/raise/with/global/nonlocal/class/attrs/dunders forbidden; `choose_arm` required; size/node limits.
- **Restricted globals**: no ambient builtins; only small safe builtin set + `math`.
- **Runtime probe** before acceptance: compile + bounded probe call; timeout; must make at least one pull.
- **Worker subprocess** (`improver/invention_engine/worker.py`): separate Python process (`-I`), clean env, JSON stdin/stdout protocol, rlimits (CPU/AS/FSIZE/NOFILE/NPROC/CORE), timeout.
- **OS isolation (when bwrap available)**: unshare net/pid/user, uid/gid 65534, read-only binds for system/lib/repo, tmpfs `/tmp`, die-with-parent, no-new-session/new namespaces.
- **Seccomp (defense-in-depth)**: deny-list blocks socket/connect/bind/exec/fork/clone/ptrace/mount/namespace/sysmodule/keyctl families; requires `PR_SET_NO_NEW_PRIVS`; worker fails closed when `--require-seccomp` is set and filter cannot be applied.
- **Fail-closed gate**: if required isolation profile needs bwrap and bwrap is unavailable, evaluator returns isolation-gate failure rows (no silent downgrade).

## Evidence / receipts
- **Hash-bound execution receipt** (`improver/evaluation_engine/security_profile.py`): canonical JSON SHA256 over receipt body; binds candidate id/kind/code hash/mechanism hash, task spec hash, generation/parent, policy hash, required/actual isolation profile, controls, execution/result, environment, rejection reason.
- **Local-dev signature only**: HMAC-SHA256 only when `RSIX_RECEIPT_SIGNING_KEY` is explicitly provided. Not an external trust anchor.
- **Standalone verifier** (`verification/receipt_verifier.py`): recomputes hash, checks required fields/profile consistency/controls hash/result hash/signature (when key provided), rejects tampered/contradictory receipts.

## Integrity checks
- `verification/SHA256SUMS.txt` + `verification/offline_verifier.py` + tamper tests.
- CI workflow `verify-evidence` regenerates/checks status and runs offline verifier + tamper tests.

## Not implemented / not claimed
- No strict seccomp allow-list.
- No kernel attestation / host attestation.
- No external key management / trust anchor.
- No CAIN authorization service / MCPGate enforcement in this codebase.
- No global replay ledger for receipt IDs. Since Stage 20.26 a local ledger refuses duplicate receipts and reused authorizations, with [known gaps](evidence/rsix/stage20/stage20.26-authorization-ledger/README.md).
