# Worker Isolation Report (Local)

## Observed
- Program evaluation path: `improver/evaluation_engine/evaluator.py` prevalidates code, then executes via subprocess worker `improver/invention_engine/worker.py`.
- bwrap path (when available): `--unshare-net --unshare-pid --unshare-user --uid 65534 --gid 65534 --disable-userns` + ro-binds + tmpfs + die-with-parent, stripped env, rlimits (CPU/AS/FSIZE/NOFILE/NPROC/CORE), wall-clock timeout, JSON-only I/O, fail-closed.
- Worker applies seccomp deny-list (default allow, EPERM for dangerous syscalls incl socket/connect/bind/execve/fork/clone/ptrace/mount/...) with `PR_SET_NO_NEW_PRIVS` before candidate code execution. Evaluator passes `--require-seccomp` in bwrap path (fail closed if unavailable).
- Local demonstration: worker executed successfully as uid/gid 65534; seccomp blocked socket (EPERM) while benign computation succeeded.

## Gaps (honest)
- Seccomp is deny-list (not strict allow-list) — defense in depth, not formal minimality proof.
- Host/container runtime is root; unprivileged identity is bwrap user-namespace mapping (65534), not a provisioned host OS service account.
- Fallback when bwrap unavailable is weaker (process+rlimits, no seccomp requirement) — should be explicit policy gate/fail-closed for governed production profile.
- No independent certification.

## Mandatory isolation gate
- Evaluator fails closed when bwrap is unavailable for required hardened profile (`OS_ISOLATED_UNPRIVILEGED_SECCOMP`).
- No silent downgrade to weaker subprocess-only path for governed candidate execution.
