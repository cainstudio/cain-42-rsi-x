# Campaign 4F.4 Report (partial, honest)

## Baseline
Starting point: 4F.3 commit `d882ef2` on `campaign4f3-universal-execution-boundary-2026-12-20`. No historical scientific artifacts changed. No scientific computation run.

## Scorecard
1. Execution paths discovered: 23 (inventory; unknown beyond search possible).
2. Protected by canonical boundary (integrated+syntax-ok): 6.
3. Protected and runtime-adversarially tested: 2 (gate 9/9; run_rsix.py confirmatory blocked before execution).
4. Explicitly disabled fail-closed: 0.
5. Unprotected (known): 15 (incl 2 reverted).
6. Unknown: possible.
7. Real runner directly invokable without auth? YES for unintegrated runners.
8. Shell/subprocess bypass? YES possible (application-level only).
9. Dev auth can trigger confirmatory? Blocked when gate invoked; unintegrated paths have no gate.
10. Candidate promoted without auth? NOT PROTECTED.
11. Inheritance without auth? NOT PROTECTED.
12. Research memory/evidence registries modified without auth? NOT PROTECTED.
13. Authorization consumption atomic? NO.
14. Replay concurrently? POSSIBLE (no atomic consume ledger).
15. Consumed after restart? NO durable consumption.
16. Trusted key custody operational? BLOCKED.
17. External approval independently verified? NO.
18. Offline verifier passes? see `verify_campaign4f4.py`.
19. Historical scientific artifacts changed? NO.
20. Scientific computation performed? NO.
21. Single largest remaining blocker: universal enforcement not achieved (most real execution/state-mutation paths unintegrated/bypassable) + no operational external key custody/approval.

## Status
AGI: NOT ESTABLISHED. RSI: EXPERIMENTAL. BOUNDED/FULL/SECOND-ORDER/RECURSIVE RSI: NOT ESTABLISHED. INDEPENDENT EXTERNAL REPLICATION: 0.
