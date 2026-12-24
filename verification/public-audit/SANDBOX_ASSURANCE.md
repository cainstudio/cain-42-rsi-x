# Sandbox Assurance

## Layers
1. **AST/static validation** (`sandbox.py`): blocks imports, dunder names/attrs, non-allowlisted nodes, attribute access except `math.<safe>` / `rng.<safe>`, dangerous names (`open`, `eval`, `exec`, `__import__`, etc.). Probe executes with no ambient builtins and timeout.
2. **Worker process** (`worker.py`): separate process, stripped env, rlimits (CPU/AS/FSIZE/NOFILE/NPROC/CORE), timeout, JSON-only I/O.
3. **bwrap OS container** (when available): unshared network/pid, read-only binds for /usr/lib/lib64/repo, tmpfs /tmp, no host home mount, die-with-parent.

## Adversarial smoke observations (this environment)
- `open('/etc/shadow')` / env/import/subprocess/getattr payloads: rejected at prevalidation (fail closed).
- Direct worker memory bomb (`[1]*(10**8)`, mem limit 64MB): rejected with MemoryError (fail closed).
- Direct bwrap test: `/etc/shadow` not mounted/readable (`FileNotFoundError`); socket connect blocked in unshared net (`OSError`).

## Limitations (honest)
- Running as root in container; no separate unprivileged user identity created.
- No seccomp profile applied.
- No dedicated mount namespace policy beyond bwrap binds; repo is read-only mounted.
- Network isolation relies on bwrap unshare-net when used; fallback path (no bwrap) would be weaker and is only acceptable if explicitly treated as degraded (current env has bwrap).
- AST allowlist is defense-in-depth, not a proof of perfect Python isolation by itself.
