# Worker Isolation Report (Local)

## Observed
- Program evaluation path: `improver/evaluation_engine/evaluator.py` prevalidates code, then executes via subprocess worker `improver/invention_engine/worker.py`.
- Worker isolation: bwrap used when available (`--unshare-net --unshare-pid --ro-bind /usr,/lib,/lib64,<repo> --proc --dev --tmpfs /tmp --die-with-parent --new-session`), stripped env, rlimits (CPU/AS/FSIZE/NOFILE/NPROC/CORE), wall-clock timeout, JSON-only I/O, fail-closed.
- bwrap available in this environment: YES.
- Actual execution identity: root in container (`uid=0 gid=0`) - dedicated unprivileged worker identity NOT ESTABLISHED.
- Seccomp/profile: NOT IMPLEMENTED.
- Fallback when bwrap unavailable: process+rlimits only (weaker); code path exists.

## Tests
- Benign program executes (control): PASS.
- Malicious/escape payloads rejected (prevalidation): PASS.
- Memory bomb fail-closed: PASS.
- Direct bwrap: /etc/shadow not mounted/readable; network blocked by unshare-net: PASS.

## Gaps (honest)
- No dedicated unprivileged UID/GID.
- No seccomp.
- No independent container runtime attestation.
- Fallback mode should be made explicitly policy-gated for production.
