# RSIX Campaign Entrypoint Enforcement Matrix

Status: PARTIAL (read-only audit + partial hardening). Date: 2026-12-25.
Source branch/commit: research/b731b1 @ dd12ce23137b65e35ff1f693cae11755fb1ed2d4

| Entrypoint / path | Exists on b731b1 | Guard/gateway enforced | Commit/protocol/manifest bound | Durable nonce | Status |
|---|---:|---:|---:|---:|---|
| `run_campaign2.py::main()` | yes | YES (hardened guard call) | receipt helper supports; mandatory only when receipt provided; default deny without receipt | gateway durable nonce (gateway path) | PARTIAL |
| `run_rsix.py::run_all()` | yes | YES (hardened guard call) | same as above | same | PARTIAL |
| `governance/governed_runner.py` (library runner) | yes | YES (gateway.execute) | payload/action/target bound; commit/protocol/manifest not fully bound | durable nonce added | PARTIAL |
| `run_campaign3.py` / `run_campaign4*.py` | not on this branch | N/A here | N/A | N/A | OPEN (must bind before use) |
| `research/b731b1/so2/so2.py` | yes | NO | NO | NO | OPEN |
| `research/b731b1/so2/analyze_so2.py` | yes | NO (analysis) | NO | NO | OPEN (low risk, but unbound) |
| direct module import/call of evaluator/generator | yes | NO | NO | NO | OPEN |
| subprocess/alternate CLI launcher | possible | NO | NO | NO | OPEN |
| worker interfaces | none identified as standalone service | N/A | N/A | N/A | OPEN/UNKNOWN |

## Summary
- Protected/hardened: 2 legacy script entrypoints (default fail-closed) + governed_runner gateway path.
- Unprotected/OPEN: research scripts, direct library calls, alternate launchers/subprocess paths, future campaign scripts.
- "Every protected campaign execution path" is NOT proven covered.
