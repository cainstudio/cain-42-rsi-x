# Campaign 4F.2 Audit Report (engineering/verification only)

**Date:** 2026-12-20  
**Scope:** reconcile published state + authorization gate reality. No scientific compute, no confirmatory execution, no promotion.

## 1. Remote/branch reality (verified)
- `campaign4b-dev-evidence-2026-12-20` = `60183b106ceb410a2bd7491a87d3efc09a7abcfb`
- `campaign4c-instrumented-discovery-2026-12-20` = `0b73cdeb5ad498a25762a29009c64e7b093aab1d` (remote; local clone used in 4F.1 was based on 8b1a7c6, now behind remote)
- `campaign4f-repro-audit-2026-12-20` = `541f3a9b859a3e5f0f32e112e91a8720cf4c054a`
- `campaign4f1-auth-gate-2026-12-20` = `7eb669292d056ccc594a76ed54bec6dc6d96a337` (published this session)
- Reported commits 03348a6/505ebe3/9ae1ccd/8b1a7c6: 9ae1ccd and 8b1a7c6 were verified earlier in-session on other branches; 03348a6/505ebe3 not found in fetched refs (UNVERIFIED/NOT FOUND in this audit).

## 2. Canonical authorization implementation
- **Canonical candidate (tested):** `experiments/campaign4f1/authorization_gate.py` + `run_experiment_gate.py` (HMAC-SHA256, trusted key outside repo, hash/budget/expiry/revocation/approver checks). 9/9 adversarial tests PASS.
- **Legacy `runner_gate.py`:** NOT PRESENT in audited branches (`campaign4c-instrumented-discovery-2026-12-20@8b1a7c6` / 4F.1 worktree). No ambiguous runtime fallback observed; but also no system-wide integration.

## 3. Execution-path coverage (real)
Inventory (`EXECUTION_PATH_INVENTORY.json`, n=23): main runnable/confirm-mentioning paths include `run_rsix.py`, `run_campaign2.py`, `run_campaign3.py`, `run_campaign4_dev_pilot.py`, campaign4b/4c dev scripts, verifiers, and the 4F.1 gate scripts.
- **Protected by canonical gate:** only `experiments/campaign4f1/run_experiment_gate.py` (demo gate) — **NOT integrated** into actual experiment runners.
- **Unprotected/unknown:** all other execution paths (they do not call the gate). This means **system-wide enforcement is NOT achieved**.
- Direct-bypass risk: HIGH for actual runners (`python3 run_campaign3.py ...` etc) because no gate hook exists.

## 4. Gate verdicts (honest)
- Gate A (one canonical interface): PARTIAL (canonical exists; legacy absent but no migration/integration).
- Gate B (execution coverage): FAIL/PARTIAL — inventory done, integration not done.
- Gate C (trusted authority): PARTIAL/BLOCKED — local key-file design tested; no operational external key custody/IAM.
- Gate D (adversarial security): PARTIAL — gate unit/adversarial tests pass (9/9); system-wide bypass tests NOT PASS.
- Gate E (evidence lineage): PARTIAL — C3 recomputed; cross-branch full graph incomplete.
- Gate F (research memory): DESIGNED_NOT_IMPLEMENTED.
- Gate G (resource planning): PARTIAL — recomputation done (n~72 MDE=0.02); planner cannot launch.
- Gate H (external reproduction readiness): PARTIAL — packages published; independent external replication 0.

## 5. Hard answers
1. Canonical: 4F.1 HMAC gate (tested). 2. Invoked by: gate demo only. 3. Bypassable: all real runners. 4. Agent self-authorize: blocked when trusted key unavailable (tested); if key leaked/controlled = fail. 5. Replayed/revoked: blocked by gate tests. 6. Key governance: designed/local-tested, NOT operational external custody. 7. Evidence graph nodes/edges: 9/4 (4D verifier). 8. Complete raw-data lineage: C3 verified; C4/4B/4C partial/cross-branch. 9. Research memory: schema/docs only. 10. ~72 estimate: supported by C3 SD recomputation (n=72 for MDE=0.02@80%). 11. External reproduction package: PARTIAL/READY_FOR_EXTERNAL_REPRODUCTION. 12. Independent external replication: 0. 13. Ready for new candidate-discovery campaign: DEV-ONLY with gates; NOT confirmatory-ready. 14. Single most important blocker: **no system-wide execution-boundary integration + no operational external authorization/key custody**.

## Status
AGI: NOT ESTABLISHED. RSI: EXPERIMENTAL. BOUNDED/FULL/SECOND-ORDER/RECURSIVE: NOT ESTABLISHED. INDEPENDENT EXTERNAL REPLICATION: 0.
