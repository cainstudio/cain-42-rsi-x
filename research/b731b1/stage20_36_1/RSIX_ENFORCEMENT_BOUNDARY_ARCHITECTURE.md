# RSIX Enforcement Boundary Architecture (Closure Design)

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

## Design goal
No protected campaign execution without valid, verified, single-use authorization.

## Boundary choice
- **Application layer (necessary, insufficient alone):** centralized `authorize_and_execute()` gateway API; all entrypoints call it; library functions require execution context token issued by gateway.
- **Process/service layer (stronger):** dedicated execution service holds no signing key; accepts only signed receipts; runs jobs in isolated worker process/container; emits signed execution receipt.
- **OS layer (required for hostile same-user claim):** immutable code image, read-only mount, separate OS users, container/seccomp, no shell access for worker except bounded command.

## Minimum enforceable now (app-level)
1. Single gateway function for all campaign actions.
2. Mandatory receipt v2 (repo, commit, clean tree, code manifest, protocol hash, campaign/action type, approver key/signature, expiry, single-use nonce).
3. Durable nonce + ledger anchor.
4. Protected entrypoint registry checked in CI.
5. Guard at CLI entrypoints + at top of run_generation/run_all/run_governed_generation.
6. Standalone verifier.

## What app-level cannot guarantee
- A same-user hostile process can modify Python files, bypass imports, patch guard, or call lower-level functions.
- Therefore "impossible within all threat models" is false; claim must be scoped to "explicitly tested threat model".

## v2 receipt verification (required fields)
repo, commit, clean_worktree, protocol_path/hash, manifest hash/paths, campaign_id, action_type, approver_id/pubkey/signature, issued_at/expires_at, single_use_nonce, ledger_anchor, allowed_entrypoints, resource_limits.

## Rename-seeding / selection-bias note
`rename_delta == 0.0` is not implemented in this repo's inspected code. Before using as CI gate, define: exact metric, inputs, expected zero condition, tolerance, and anti-gaming controls. A single metric cannot resolve all selection bias.
