# RSIX Stage 20.36 Final Closure Plan

Status: READ-ONLY FORENSIC/DESIGN (no code changes, no merge/rebase/cherry-pick, no campaigns, no key generation)
Date: 2026-12-25
Author: session (automated inspection)
Repo: /root/la-rsix-2026-12-18/10_working/cain-42-rsi-x
Branch: research/b731b1
HEAD: 7fa2ebea6efaf846e01d2235faa052a9ab660d23
origin/main: e49e58dd679c0f1297c8a4c00f3d167e4bae0f54
Engineering baseline (Stage 20.35/36 line): db1ed59be0bcd354fc8a334caa2c382a80d37433
Merge-base(main,HEAD): 4d443f380f23ded0d206a48cffe9a691cac7385f
AGI NOT ESTABLISHED. RSI EXPERIMENTAL. LEVEL E NOT ESTABLISHED. FULL RSI-X LOOP NOT ESTABLISHED. INDEPENDENT EXTERNAL REPLICATIONS: 0.

## Milestone M36.1 — Baseline reconciliation (review/docs only)
- Files: reconciliation docs only.
- Security: prevents wrong-baseline patching.
- Tests/CI: none.
- Evidence: baseline reconciliation doc + hashes.
- Acceptance: maintainer selects integration base (main vs b731b1).
- Authorization: none (done read-only).

## M36.2 — v2 receipt schema + verifier
- Files: `governance/campaign_receipt_v2.py`, `verification/campaign_receipt_verifier.py`, schema JSON.
- Security: commit/protocol/manifest/action/expiry/nonce/signature binding.
- Tests: forged/wrong-key/expired/replay/commit-substitution/manifest/protocol/action/campaign-id/dirty-tree.
- CI: governance tests workflow.
- Acceptance: all tests pass; verifier offline PASS.
- Auth required: code-change approval.

## M36.3 — Entrypoint binding completeness
- Files: run_campaign2.py/run_rsix.py/governed_runner/future campaign scripts; protected entrypoint registry.
- Security: default deny on all protected entrypoints.
- Tests: direct run, subprocess, alternate launcher, import-path tests.
- Acceptance: inventory has no UNPROTECTED protected-campaign path.
- Auth required: code-change approval.

## M36.4 — Durable atomic nonce/receipt consumption
- Files: gateway/ledger/store.
- Tests: concurrent race, crash recovery, corruption/truncation.
- Acceptance: single-use proven under concurrency test.
- Auth required: code-change approval.

## M36.5 — CI + rename_delta definition
- Files: workflow + test.
- Security: regression gate.
- Tests: `rename_delta == 0.0` (after definition) + all governance suites.
- Acceptance: CI green with run ID.
- Auth required: code-change approval.

## M36.6 — Operational trust separation (external)
- Files: docs/runbooks only in repo; no private keys.
- Acceptance: off-host approver + witness provisioned and evidenced.
- Auth required: operational authorization.

## Smallest safe closure set
M36.2 + M36.3 + M36.4 + M36.5 on a clean main-based branch.

## Not authorized now
Code changes, merge/rebase/cherry-pick, campaigns, key generation, policy/frozen-evidence changes, publication of protected IP.
