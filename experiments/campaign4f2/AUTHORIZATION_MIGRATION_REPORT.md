# Authorization Migration Report

| Implementation | Status | Action |
|---|---|---|
| experiments/campaign4f1/authorization_gate.py (HMAC) | CANONICAL CANDIDATE | Keep; wire into all runners |
| experiments/campaign4f/execution_gate/runner_gate.py (non-HMAC) | LEGACY | Do not use for confirmatory; migrate callers to canonical |
| Direct scripts (run_campaign*.py) | UNPROTECTED | Must be wrapped/disabled for confirmatory |

No ambiguous fallback implemented. Full migration BLOCKED pending system-wide runner integration.
