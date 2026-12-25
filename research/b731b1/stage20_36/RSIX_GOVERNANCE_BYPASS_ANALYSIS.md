# RSIX Governance Bypass Analysis

Status: DRAFT FORENSIC/DESIGN ARTIFACT (read-only inspection; no campaigns run; no code/policy/frozen evidence changed)
Date: 2026-12-25
Author: session (automated inspection)
Repository: /root/la-rsix-2026-12-18/10_working/cain-42-rsi-x
Branch: research/b731b1
Exact source commit inspected: db1ed59be0bcd354fc8a334caa2c382a80d37433
Worktree: dirty only by pre-existing untracked research/b731b1/RSIX_*AUDIT/*MAP/*PLAN files; no tracked modifications.
AGI NOT ESTABLISHED. RSI EXPERIMENTAL. LEVEL E NOT ESTABLISHED. FULL RSI-X LOOP NOT ESTABLISHED. INDEPENDENT EXTERNAL REPLICATIONS: 0.

## Summary
Governance is demonstrable for the governed runner path but **not mechanically unavoidable** for campaign execution in this repo. Default posture for legacy campaign scripts is effectively allow.

## Identified bypass / weakness paths

| ID | Path | What happens | Why bypass works | Severity | Evidence |
|---|---|---|---|---|---|
| B-01 | `python run_campaign2.py` | Runs campaign2 end-to-end | `_rsix_guard()` is defined but never called; no gateway/receipt check | HIGH | `run_campaign2.py` lines ~22-31 define guard, no call; `main()` executes directly |
| B-02 | `python run_rsix.py` (default env) | Runs G0-G5 campaign | Guard exists in `run_all()` but blocks only if `RSIX_REQUIRE_GOVERNANCE=1` (default off) | HIGH | `run_rsix.py` calls `require_governance_context` but `governance/guard.py` allows unless env set |
| B-03 | Unset/manipulate env (`RSIX_REQUIRE_GOVERNANCE`) | Disables guard | Guard is an env-var check in same trust domain | HIGH | `governance/guard.py` |
| B-04 | Direct import of `run_generation` / evaluator functions | Executes generation logic without script guard | No gateway at function boundary | HIGH | `run_rsix.py`, `run_campaign2.py` expose callable functions |
| B-05 | Alternate launcher/subprocess | Invokes script via another script/shell/notebook | No central mandatory execution service | HIGH | No single enforced entrypoint |
| B-06 | Modified local copy of guard/gateway | Removes checks | Code is mutable in working tree; no signed code manifest enforcement at runtime | MEDIUM/HIGH | No runtime self-integrity check binding code hash to receipt |
| B-07 | Forged/stale/replayed receipt (if gateway used) | Gateway mitigates some cases | Gateway checks signature/trust root/expiry/nonce/revocation/payload hash; but nonce set is in-memory per process, revocation file local/mutable, no commit/protocol binding in schema | MEDIUM | `governance/gateway.py` validates action/target/payload, not repo commit/protocol hash |
| B-08 | Receipt scope confusion | Receipt valid for one action reused for different campaign semantics | Schema binds action/target/payload_hash but not campaign_id/commit/protocol_hash/code manifest | MEDIUM | `governance/models.py` / `governance/gateway.py` |
| B-09 | Unauthorized worker/subprocess inside authorized run | Worker runs unbounded code | No OS sandbox/network isolation; fn() executes arbitrary callable | MEDIUM | gateway executes callable; status notes no OS-level sandbox |
| B-10 | Research scripts (`research/b731b1/so2/so2.py`) | Can run study logic directly | Not wired to gateway | MEDIUM | file exists, no governance binding |

## What is NOT a bypass (demonstrated controls)
- Unknown governor pubkey/signature invalid => denied by gateway.
- Payload substitution => denied (payload_hash mismatch).
- Expired/revoked/nonce-reused receipt => denied (within gateway process / revocation state).
- Unreadable revocation state => fail closed.

## Core gap
The governance enforcement point exists as a library but is not a mandatory, OS-level, commit+protocol-bound execution boundary for all campaign paths.
