# Security Implementation Roadmap (ordered)

1. Canonical repository baseline — reconcile 4F.6/4F.7A/4F.7B/4F.7C lines. Evidence: reconciliation docs. Missing: merge/cherry-pick decision.
2. Complete execution-path inventory — static+runtime discovery. Missing: exhaustive inventory.
3. Operation-level authorization — guard inside callable ops, not only __main__. Missing: implementation.
4. Imported-callable protection — enforce on import-called main/functions. Missing.
5. State-mutation/promotion authorization — gate candidate promotion, inheritance, memory/evidence writes. Missing.
6. Durable atomic authorization consumption — single-use ledger, concurrency+restart safe. Missing.
7. Replay resistance — consumed/expired/revoked checks with durable store. Missing.
8. Subprocess/worker isolation — OS/process boundaries. Missing/BLOCKED.
9. External key custody/independent approval — operational service. BLOCKED.
10. Standalone offline verification — verifier for inventory+tests+hashes. Partial.
11. Independent adversarial review — external reviewer. NOT_STARTED.

Each item requires runtime evidence before "enforced" claim.
