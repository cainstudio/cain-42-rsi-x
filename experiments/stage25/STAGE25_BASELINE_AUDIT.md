# STAGE25 Baseline Audit

Date: 2026-12-22 (UTC runtime context)
Auditor: automated session (codex/opencode)
Canonical branch: `stage19-full-rsi-closure-2026-12-22`
Local HEAD: `91ad7f657a2d10595802957c9293b7b592f5c921` (`91ad7f6`)
Remote HEAD: `91ad7f657a2d10595802957c9293b7b592f5c921` (origin/stage19-full-rsi-closure-2026-12-22) — MATCH
Working tree: clean except untracked `experiments/campaign4f10/operation_auth.py` (pre-existing, left untouched)

## Verified ancestry / key evidence
- `76327af` — 4F.17 partial: 7 unresolved op-level bypass surfaces closed (scoped smokes)
- `038d3dd` — 4F.18 partial: first real governed solver-improvement pilot executed (negative/inconclusive)
- `0ea34ed` — 4F.19 start: 4F.18 evidence hashes + negative-result forensics
- `70a57b5` — Stage 23 snapshot (partial)
- `1724693` — Stage 23.1.1: PREREG_DIAGNOSTIC_V2 frozen/hash-verified (no eval run)
- `91ad7f6` — Stage 24 honest closure-challenge snapshot (NOT DEMONSTRATED)

## Preserved historical results (not modified)
- 4F.18 governed pilot: random confirm mean 0.19212245496724317, guided 0.13318022564307852, delta -0.05894222932416464, verdict NO_CREDIBLE_ADVANTAGE_REDESIGN, no adoption. Ledger shows receipt issued+consumed.
- 4F.19 forensic: observations/hypotheses separated; protocol deficiencies documented.

## Preregistration (inspected)
- File: `experiments/campaign4f19/PREREG_DIAGNOSTIC_V2.json`
- status=FROZEN_BEFORE_NEW_EVAL, created_utc=2026-12-22, starting_commit=70a57b5
- SHA256: f9f7dbe4416e61e83c65a55112d5749cfb3368aaba0cae7e959dc4b91449e961 (manifest match=true)
- Provenance discrepancy identified: salt contains `2026-12-23` while created/commit date is 2026-12-22. See `SALT_PROVENANCE_CLARIFICATION.md`. Historical prereg NOT modified.

## Unresolved scientific/engineering dependencies (first unmet prerequisites)
1. Prereg provenance discrepancy documented (this stage) — needs clarification record; new protocol only if chronology cannot be established for use.
2. Standalone verifier semantic completeness (missing execution-record/result-binding/external-checkpoint/revocation-replay semantics) — PARTIAL.
3. Full 16-op direct/alias/nested/alternate/concurrent matrix + legacy guard reconciliation — PARTIAL.
4. Runtime resource enforcement (OS-hard) — NOT RUN.
5. Fresh anonymous-clone reproduction of latest commit — NOT RUN (only 849308f local clean-clone recorded).
6. Frozen diagnostic experiment execution under V2 (only after prereqs) — NOT RUN.
7. G0-G3 improver protocol + experiment + causal ablations + transfer + repeated recursion — NOT RUN.
8. Independent external replication — NOT ESTABLISHED.

## Scientific status (unchanged)
AGI NOT ESTABLISHED. FULL RSI-X CLOSURE NOT ESTABLISHED. IMPROVER IMPROVEMENT NOT SUPPORTED. CAUSAL INHERITANCE NOT ESTABLISHED. REPEATED RECURSION NOT ESTABLISHED. EXTERNAL REPLICATION NOT ESTABLISHED. STAGE 42 NOT ESTABLISHED.
