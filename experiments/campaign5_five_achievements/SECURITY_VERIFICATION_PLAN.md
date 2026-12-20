# Security Verification Plan

1. Inventory all execution/state-mutation paths (static + runtime discovery).
2. For each path: prove fail-closed before compute/mutation or disable.
3. Adversarial tests: missing/invalid/expired/revoked/replay/concurrent/binding mismatch/direct/import/subprocess.
4. Atomic consumption tests (concurrency + restart).
5. Independent offline verifier (no runtime trust).
6. External security reviewer with threat model + test access.
7. Publish residual risks.

Current: steps 1-2 partial; 3-7 incomplete. No independent security certification.
