# Security Roadmap (ordered)

| # | Item | Existing evidence | Missing | Test required | Dependency |
|---|---|---|---|---|---|
| 1 | Canonical baseline | 4F.7C reconciliation (c1ee713 line has markers; 7eed17b lacks) | single canonical enforced branch/commit | diff + guard-presence matrix | none |
| 2 | Complete execution-path inventory | 4F.7A static 17 compute/22 state-mixed; 3 unresolved | dynamic/import-callable/CI full enumeration | inventory verifier + manual review | 1 |
| 3 | Operation-level authorization | entrypoint guard in boundary; fail-closed default | auth inside protected ops (run_generation/eval/promote/inherit) | direct import-call invocation denied before compute | 2 |
| 4 | Imported-callable protection | 4F.7B static risk noted | runtime deny tests | call internal functions without auth => no side effects | 3 |
| 5 | State-mutation/promotion/inheritance auth | none | guarded state transition API + ledger | unauthorized promote/inherit/memory write blocked | 3 |
| 6 | Durable atomic auth consumption | none | single-use ledger, CAS/lock | concurrent replay test (1 success max) | 3 |
| 7 | Replay resistance | expiry/revocation checks in gate | consumed-id persistence across restart | restart+reuse denied | 6 |
| 8 | Subprocess/worker isolation | none | launcher wrapper + OS/container perms | subprocess/nested/background bypass tests | 3 |
| 9 | External key custody/independent approval | local key-path design BLOCKED | HSM/service, separate approver | approval flow test + key non-exposure | 6 |
| 10 | Standalone offline verifier | 4F.4 scope verifier only | full inventory+runtime evidence verifier | tamper/missing-artifact fail-closed | 2-8 |
| 11 | Independent adversarial review | none | external researcher | published report | 10 |

No universal enforcement claim until 1-8 tested for declared scope.
