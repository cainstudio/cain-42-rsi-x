# Campaign 5 — Five-Achievement Mission Baseline

**Date:** 2026-12-20 (UTC, session audit)  
**Repo:** https://github.com/cainstudio/cain-42-rsi-x  
**Local workspace audited:** /root/RSI-X (not a git repo), /root/RSI-X-v2-evidence (verified bundle), remote GitHub branches (API/clone verified)  
**Status:** baseline/reconciliation only. **No scientific experiments launched. No sealed holdout accessed. No confirmatory execution.**

## True baseline (reconciled)
- Remote default `main` at audit: `f988c64a53a5eb7a889e51b28d03ff35df29a4c9` (before this mission branch).
- Published evidence branches (verified): `campaign4b-dev-evidence-2026-12-20` (`60183b1`/`9ae1ccd`/`ff761887` line), `campaign4c-instrumented-discovery-2026-12-20` (`0b73cde` head observed), `campaign4f-repro-audit-2026-12-20` (`541f3a9`), `campaign4f1-auth-gate-2026-12-20` (`7eb6692`), `campaign4f3-universal-execution-boundary-2026-12-20` (`3ee8ee2`), `campaign4f5-real-runner-enforcement-2026-12-20` (`d88d4ac`), `campaign4f5r-provenance-reconciliation-2026-12-20-v2` (`c4698de`), `campaign4f6-fail-closed-runner-enforcement-2026-12-20` (`a1d50bd`), `campaign4f7a-complete-execution-inventory-2026-12-20` (`c1ee713`), `campaign4f7b-dynamic-execution-bypass-audit-2026-12-20` (`08b0659`), `campaign4f7c-operation-level-authorization-2026-12-20-v2` (`8d16557`), `campaign4d-fresh-dev-freeze-2026-12-20` (`cf4c734`), `cain42-master-public-evidence-readme-2026-12-20-v2` (`333e807`), `cain42-complete-public-rsi-evidence-homepage-2026-12-20` (`669051e`).
- Divergence: 4F.5 lines diverged (3ee8ee2 vs d88d4ac, ahead 7/behind 7) — reconciled as PARTIAL/BLOCKED (see 4F.5R).

## What is actually evidenced (internal / session-verified)
- RSI-X v2 bundle: offline verifier 65/65 PASS, tamper PASS (local, same operator). G0→G5 +0.1064 CI [+0.0296,+0.1833] supported (synthetic scope). 2nd-order +0.0350 CI [-0.0040,+0.0738] INCONCLUSIVE. Transfer scope-qualified.
- C3: selected G9 within random range; INCONCLUSIVE (verifier PASS).
- C4/C4B/C4C dev pilots: REDESIGN_REQUIRED on fresh-holdout procedure superiority (matched compute). C4C: PDE shrinkage lower but RPS beat PDE on fresh.
- C4D-FRESH: prereg frozen (SHA e1222f77…), NOT EXECUTED.
- Security: HMAC gate 9/9 PASS (component). Entrypoint fail-closed default added (4F.6). 8/23 known runners integrated+syntax-ok; 0 disabled fail-closed; ~15 unprotected; state transitions unprotected; replay not atomic/durable; external key custody BLOCKED; universal enforcement NOT ESTABLISHED.

## Leakage / bias / gaps identified
- Selection/winner's curse (C3/C4/C4B): screening optimism vs fresh holdout.
- Small dev samples (underpowered for MDE=0.02 except planned C4D-FRESH 72).
- No independent external replication.
- No confirmatory sealed-holdout run under frozen prereg with external authorization.
- Security: entrypoint guards only; import-callable/subprocess/OS bypass possible; no atomic consume; no operational external approver.

## Prioritized blockers
1. No unaffiliated external replication (blocker for Achievements 1,5 verification).
2. No confirmatory fresh-task superiority run (authorized, frozen, untouched) (Achievement 2).
3. No preregistered second-order meta-improvement test with matched controls on untouched tasks (Achievement 3).
4. No multi-generation transfer experiment executed/preserved as preregistered (Achievement 4).
5. Universal execution enforcement / external key custody / independent security review (Achievement 5).
