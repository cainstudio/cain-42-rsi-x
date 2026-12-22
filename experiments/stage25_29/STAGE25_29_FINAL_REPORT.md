# Stage 25.29 Final Report (partial)

Baseline: 744606d verified. Frozen prereg hash f9f7dbe4... unchanged. operation_auth.py untouched.

## Classifier audit (real)
`governance/execution_state.classify_recovery()` tested across states:
- CONSUMED/STARTED/RUNNING/INTERRUPTED/PARTIALLY_COMMITTED/RECOVERY_REQUIRED => UNKNOWN (manual inspection) — fail-closed.
- COMPLETED + matching hash => ALREADY_COMMITTED.
- COMPLETED + hash mismatch => UNRECOVERABLE.
- FAILED/REJECTED/RECOVERED => SAFE_TO_RECONCILE (new authorization required).
- Missing record => UNKNOWN.

## Real crash test (subprocess SIGKILL)
- Child process consumed receipt, created execution record, transitioned to STARTED, then was killed (SIGKILL, rc=-9).
- Durable DB state after kill: STARTED.
- Classifier result: UNKNOWN / "nonterminal_state_started_requires_manual_inspection".
- No false COMPLETED. No auto-rerun.

## Not completed
Full A–M deterministic crash matrix, DB/WAL fault injection, concurrent recovery workers, independent offline verifier, fresh-clone/CI.

Verdict: PARTIAL. Unsafe automatic rerun not observed; ambiguous state classified UNKNOWN.
