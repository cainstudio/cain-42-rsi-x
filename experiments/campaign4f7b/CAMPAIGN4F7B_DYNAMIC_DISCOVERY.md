# 4F.7B Dynamic/CI/Import-Callable Audit (static)

Verdict: **PARTIAL/BLOCKED** (no runtime tests executed).

- Dynamic/importlib/getattr/subprocess signals documented in JSON.
- Workflows inventoried statically; none triggered.
- Callable functions (run_all/main/guard/authorize/run_generation) identified; guards are entrypoint-level in patched runners, so import-callable bypass risk remains plausible for non-guarded internals.

No scientific computation. No state mutation.
