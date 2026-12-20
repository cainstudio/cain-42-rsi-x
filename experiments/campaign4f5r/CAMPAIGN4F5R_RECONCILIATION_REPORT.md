# Campaign 4F.5R — Scorecard/Provenance Reconciliation

## Scope
Forensic reconciliation only. No scientific computation, no confirmatory execution, no holdout access, no promotion. No historical evidence modified.

## Commit provenance (verified via GitHub API)
- `83ed563ae72e94b9ab7c2cf9d447f34989bfa5cf` — C4F4 base referenced by d88d4ac report.
- `6ec5608` — base for 3ee8ee2 line (compare: 6ec5608...3ee8ee2 = ahead 1, behind 0).
- `3ee8ee2a445841c860e370f312b120e53aeca7ca` — on `campaign4f3-universal-execution-boundary-2026-12-20` (remote-verified). Contains `experiments/campaign4f5/CAMPAIGN4F5_STATUS.json`.
- `d88d4acd9ad8105580f7b5473a0ec6ab16a43f17` — on `campaign4f5-real-runner-enforcement-2026-12-20` (remote-verified). Contains `experiments/campaign4f5/CAMPAIGN4F5_REPORT.md` etc.
- **Ancestry:** 3ee8ee2 and d88d4ac are **DIVERGED** (compare 3ee8ee2...d88d4ac: ahead 7, behind 7). They are NOT the same implementation and NOT linear ancestors/descendants of each other.

## Why scorecards differ
Two different worktrees/branches produced two different 4F.5 artifacts:
- d88d4ac (base 83ed563, 4F.5 branch): audit/documentation pass; reports 10 known paths (8 runners + 2 gate modules), 0 integrated, 0 disabled, 8 unprotected, 0 real-runner runtime tests.
- 3ee8ee2 (base 6ec5608, 4F.3 branch): integration increment; reports 23 discovered paths, 8 integrated+syntax-ok, 2 runtime block proofs, 0 disabled, ~15 known unprotected, gate 9/9 PASS.

Neither report is "the" canonical whole-repo truth; they measure different inventories on diverged branches.

## Canonical reconciled status (conservative)
- Inventory completeness: **NOT PROVEN** (23-path search vs 10-path search; methodologies differ).
- Protected+runtime-tested real runners: **at most 2-3 proofs evidenced** (run_rsix.py, run_campaign4_dev_pilot.py, gate tests) on 3ee8ee2 line; **0** on d88d4ac line.
- Disabled fail-closed: **0** on both.
- Known unprotected: **>=8 mandatory runners** (d88d4ac) and **~15** (3ee8ee2) — conservative floor >=8.
- Replay/concurrency atomic durable: **NO** (both).
- Promotion/inheritance/state-mutation protected: **NO** (both).
- Trusted key custody operational: **BLOCKED** (both).
- Independent external replication: **0**.

## Canonical label
**PARTIAL / BLOCKED**. Universal enforcement: **NOT ESTABLISHED**. No scorecard number selected by preference; both preserved with provenance.

## Next honest step
From a single chosen base, produce one canonical inventory (named, with owner/invocation/disposition), integrate or disable-fail-closed every path with runtime tests, add state-transition guards + atomic consume/revocation/restart semantics, then publish standalone verifier + raw results.
