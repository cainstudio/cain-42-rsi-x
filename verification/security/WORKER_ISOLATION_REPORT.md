# Worker Isolation Report (Local)

## Observed
- Program evaluation path: `improver/evaluation_engine/evaluator.py` prevalidates code, then executes via subprocess worker `improver/invention_engine/worker.py`.
- Worker isolation: bwrap used when available (`--unshare-net --unshare-pid --ro-bind /usr,/lib,/lib64,<repo> --proc --dev --tmpfs /tmp --die-with-parent --new-session`), stripped env, rlimits (CPU/AS/FSIZE/NOFILE/NPROC/CORE), wall-clock timeout, JSON-only I/O, fail-closed.
- bwrap available in this environment: YES.
- Actual execution identity under bwrap: uid=65534 gid=65534 (nobody) with `--unshare-user --disable-userns` (demonstrated locally). Host process remains root; worker process is unprivileged in bwrap namespace.
- Seccomp/profile: NOT IMPLEMENTED.
- Fallback when bwrap unavailable: process+rlimits only (weaker); code path exists.

## Tests
- Benign program executes (control): PASS.
- Malicious/escape payloads rejected (prevalidation): PASS.
- Memory bomb fail-closed: PASS.
- Direct bwrap: /etc/shadow not mounted/readable; network blocked by unshare-net: PASS.

## Gaps (honest)
- Dedicated unprivileged UID/GID: IMPLEMENTED in bwrap path (65534/65534) — local demonstration; not independent certification.
- No seccomp.
- No independent container runtime attestation.
- Fallback mode should be made explicitly policy-gated for production.
