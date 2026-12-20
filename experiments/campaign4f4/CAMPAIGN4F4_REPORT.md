# Campaign 4F.4 Report (Partial / Blocked)

## Starting state
- Based on 4F.3 partial branch `campaign4f3-universal-execution-boundary-audit-2026-12-20` and remote 4F.3 branch `campaign4f3-universal-execution-boundary-2026-12-20@392b534...` (not merged here).
- Canonical gate candidate: 4F1 HMAC gate (`experiments/campaign4f1/authorization_gate.py`). 4F3 boundary module added with 10/10 adversarial gate tests.

## Hard answers
1. Execution paths discovered (python entrypoint scan): 18 (not exhaustive).
2. Protected by canonical boundary: 0 real compute runners; 2 gate-level modules only.
3. Protected and adversarially tested: gate modules only (10/10 boundary tests; 6/6 controller tests earlier). No real runner integration tests.
4. Disabled fail-closed: 0.
5. Unprotected known compute runners: 8.
6. Unknown: possible shell/CI/agent/import paths.
7. Can any real runner be invoked directly without authorization? **YES.**
8. Can shell/subprocess bypass enforcement? **YES.**
9. Can development authorization trigger confirmatory execution? When gate is used, scope/operation binding blocks mismatch; system-wide not enforced. **PARTIAL.**
10. Can a candidate be promoted without authorization? No enforced runtime gate on promotion paths. **YES/UNKNOWN.**
11. Can inheritance occur without authorization? **YES/UNKNOWN.**
12. Can research memory/evidence registries be modified without authorization? **YES** (file-level writes not gated).
13. Can same authorization be consumed concurrently? No atomic durable consumption implemented. **YES.**
14. Replay protection atomic/durable? **NO.**
15. Trusted key custody operational? **NO (BLOCKED).**
16. External approval independently verified? **NO.**
17. Offline verifier reproduces security results? Gate tests reproducible same-operator; full suite not packaged. **PARTIAL.**
18. Historical scientific artifacts modified? **NO.**
19. Any scientific computation run? **NO.**
20. Single most important blocker: **real execution paths are not wired to canonical gate; no OS-level isolation; no operational trusted custody/revocation.**

## Status
NO UNIVERSAL ENFORCEMENT CLAIM. PARTIAL/BLOCKED.
