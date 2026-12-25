# Security Model

## Trust boundaries
1. **Untrusted**: invented program code (`kind=program`, candidate code strings).
2. **Trusted-but-verified**: local runner/verifier code and committed artifacts (verified by checksums + semantic checks).
3. **Operator environment**: OS/Python/tooling; not fully trusted.

## Controls (defense in depth)
- Pre-execution AST allowlist sandbox (`improver/invention_engine/sandbox.py`): deny-by-default node types, no ambient builtins, no import/open/eval/exec/compile, restricted attributes (`math.*`, `rng.*` only), timeout-bounded probe.
- Separate worker process for program evaluation (`improver/invention_engine/worker.py`) launched by evaluator; parent does not exec candidate program code for evaluation.
- OS isolation when available: `bwrap` with `--unshare-net --unshare-pid --ro-bind` system libs + repo, `--tmpfs /tmp`, `--die-with-parent --new-session`, stripped env.
- Resource limits in worker: RLIMIT_CPU/AS/FSIZE/NOFILE/NPROC/CORE (best effort), wall-clock timeout from parent.
- Structured JSON-only worker I/O; malformed/oversized/invalid responses fail closed.
- Adoption integrity assertions in `run_rsix.py` (selected/adopted identity binding, budget equality, sandbox revalidation before adoption).
- Offline verifier (`verification/offline_verifier.py`) checks checksums, coverage, lineage/manifest consistency, summary-to-eval binding, sandbox validity of stored inventions.
- Tamper tests (`verification/tamper_tests/tamper_test.py`) cover stale checksum, lineage tamper, missing invention, semantic tamper after checksum regeneration, unsafe-code injection after checksum regeneration.

## Fail-closed rules
- Invalid/timeout/memory/worker crash/malformed output/bad return => candidate evaluation fails closed (marked failure; no success).
- Missing isolation tool is reported as weaker boundary; bwrap is used when present.
