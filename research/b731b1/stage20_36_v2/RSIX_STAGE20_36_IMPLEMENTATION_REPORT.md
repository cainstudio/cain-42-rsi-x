# RSIX Stage 20.36 Implementation Report

Status: PARTIAL IMPLEMENTATION (engineering in progress; not complete; no confirmatory campaigns)
Date: 2026-12-25
Author: session (automated)
AGI NOT ESTABLISHED. RSI EXPERIMENTAL. LEVEL E NOT ESTABLISHED. FULL RSI-X LOOP NOT ESTABLISHED. INDEPENDENT EXTERNAL REPLICATIONS: 0.

## Baseline / provenance
- Authoritative repo requested: `cainstudio/cain-42-rsi-x` (origin present in /root/la-rsix-2026-12-18/10_working/cain-42-rsi-x).
- `origin/main` (verified): `e49e58dd679c0f1297c8a4c00f3d167e4bae0f54` ("Open the post-Scan-5 phase and the remediation register").
- Active engineering branch in this workspace: `research/b731b1` @ `dd12ce23137b65e35ff1f693cae11755fb1ed2d4` (local working copy; contains governance/ code from b731b1 line not present on main).
- Isolated worktree created from origin/main: `/tmp/opencode/rsix-stage20.36` @ `e49e58d` (clean) — NOT used for implementation because governance code exists on b731b1 line, not main. This is a baseline mismatch that must be resolved by maintainer decision (cherry-pick/rebase/merge plan).
- Worktree status at report time: research/b731b1 has untracked `tests_governance/tmp_stage20_37/` and modified unstaged `tests_governance/adversarial_test_report.json` from local test runs; no frozen evidence modified.

## What was implemented (partial, on research/b731b1)
1. **Fail-closed guard (v1 hardening, partial v2 direction)** — `governance/guard.py`
   - Default DENY when no verified campaign receipt (`RSIX_AUTH_RECEIPT`).
   - Receipt verification helper: schema check, required fields, signature verification (Ed25519), action/entrypoint binding, expiry, commit binding (HEAD), clean-worktree option, protocol SHA-256 binding, code-manifest SHA-256 binding.
   - Legacy override only for non-confirmatory dev actions with explicit env + warning; forbidden for confirmatory/compounding/publication/code-change action types.
2. **Campaign entrypoint binding** — `run_campaign2.py`, `run_rsix.py`
   - B-01 fixed: `run_campaign2.py` now calls hardened guard in `main()` (previously defined but never called).
   - B-02 fixed: `run_rsix.py` upgraded guard call with action_type/entrypoint; default fail-closed.
3. **Durable nonce replay protection** — `governance/gateway.py`
   - Nonces persisted to `used_nonces.json` (atomic write) and checked across process restart; in-memory + durable check.
4. **Metric validity (M1)** — `improver/evaluation_engine/evaluator.py`
   - Added `evaluate_policy_validated()` (disjoint holdout suite/seeds; returns validated_yield primary + in-sample diagnostic).
5. **Tests added**
   - `tests_governance/test_stage20_37_binding.py` (5/5 PASS)
   - `tests_governance/test_metric_validity.py` (6/6 PASS)
   - Existing `tests_governance/test_adversarial_governance.py` (31/31 PASS, no regression)

## What is NOT implemented (OPEN)
- Full `rsix.campaign_authorization.v2` / `rsix.campaign_receipt.v2` schema as specified (commit+manifest+worktree+action typed fully enforced across all paths).
- `verification/campaign_receipt_verifier.py` standalone verifier (partial verification exists in guard).
- Full campaign entrypoint coverage for all scripts/modules/subprocess/worker paths (only run_campaign2.py/run_rsix.py hardened).
- Protected entrypoint registry enforced centrally.
- OS-level sandbox/isolation, same-user adversarial hardening.
- Independent off-host approver key / separate-host witness (operational; not provisioned).
- CI run evidence (no CI executed in this session).
- `rename_delta == 0.0` CI requirement investigation/implementation (not completed).
- Full adversarial matrix (concurrent consumption stress, DB tampering, crash recovery, path manipulation, worker-level bypass, direct module invocation all paths) — partially covered.

## Security/adversarial test results (local)
- Existing adversarial governance: 31/31 PASS.
- Stage 20.37 binding: 5/5 PASS.
- Metric validity: 6/6 PASS.
- No confirmatory/dev campaign executions performed.

## Execution paths still OPEN
- Any Python module direct import/call of internal functions (library-level bypass).
- Subprocess/alternate launcher paths not routed through guard.
- Research scripts (e.g. research/b731b1/so2/*) not gateway-bound.
- Future `run_campaign3/4*` entrypoints (not present on this branch) must be bound before use.
- Same-user code-mutation before manifest check (needs immutable image/OS control).

## Stop / authorization required
Per directive and project rules, the following remain NOT authorized: confirmatory/dev campaign execution, RUN_CONFIRMATORY_CAMPAIGN token issuance, Stage 20.37 confirmatory experiment execution, production private key provisioning/exposure, frozen scientific protocol changes, new improver policy adoption, merge into main, publishing releases/exposing proprietary IP.

## Final status
This stage delivers partial mechanical hardening and evidence. It does NOT establish a fully mechanically enforced RSI-X loop.
