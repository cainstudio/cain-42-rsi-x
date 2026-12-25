# Stage 20.30 Entry-Point Inventory (bounded)

| Entry point | Governed action | Auth enforcement | Status | Notes |
|---|---|---|---|---|
| `improver/evaluation_engine/evaluator.evaluate_mechanism` (program kind) | Execute untrusted program candidate in worker | YES (fail-closed by default; consumes local auth ledger) | IMPLEMENTED/TESTED | Real enforcement path. Local-dev auth only unless external issuer integrated. |
| `improver/evaluation_engine/evaluator.evaluate_mechanism` (param kind) | Evaluate param mechanism in-process | NO (no untrusted code exec) | DOCUMENTED | Not a sandboxed code-execution path. |
| `run_rsix.run_generation` adoption decision | Adopt mechanism/policy | HOOK (enforced when enabled/default follows enforcement env; requires ledger+auth) | PARTIAL | Hook exists in real adoption path; not proven across all external callers. |
| `improver/invention_engine/worker.py` direct CLI | Execute candidate in worker process | INDIRECT (caller must provide auth-gated path; worker itself validates sandbox/limits) | PARTIAL | Worker is execution primitive; production use should be behind evaluator gate. |
| `run_rsix.py` main / CLI run | Full experiment run | PARTIAL | PARTIAL | Uses local-dev autoauth path when explicitly enabled; research harness, not production CAIN service. |
| CI workflows / verifiers | Verification only | N/A | N/A | No governed execution/adoption. |

Open: exhaustive external-service/API entry-point audit (no CAIN/MCPGate service exists in repo).
