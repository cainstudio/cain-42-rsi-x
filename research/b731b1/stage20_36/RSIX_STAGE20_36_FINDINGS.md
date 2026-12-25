# RSIX Stage 20.36 Findings

Status: DRAFT FORENSIC/DESIGN ARTIFACT (read-only inspection; no campaigns run; no code/policy/frozen evidence changed)
Date: 2026-12-25
Author: session (automated inspection)
Repository: /root/la-rsix-2026-12-18/10_working/cain-42-rsi-x
Branch: research/b731b1
Exact source commit inspected: db1ed59be0bcd354fc8a334caa2c382a80d37433
AGI NOT ESTABLISHED. RSI EXPERIMENTAL. LEVEL E NOT ESTABLISHED. FULL RSI-X LOOP NOT ESTABLISHED. INDEPENDENT EXTERNAL REPLICATIONS: 0.

## 1. Exact repo / branch / commit
- Repo: `/root/la-rsix-2026-12-18/10_working/cain-42-rsi-x`
- Branch: `research/b731b1`
- Commit: `db1ed59be0bcd354fc8a334caa2c382a80d37433` (2026-12-22 16:23:09 +0000, "stage4f12: action inventory + hostile bypass audit + legacy guard")

## 2. Actual worktree status
- Tracked modifications: none observed.
- Untracked (pre-existing): `research/b731b1/RSIX_ARCHITECTURE_AUDIT.md`, `research/b731b1/RSIX_BASELINE_AUDIT.md`, `research/b731b1/RSIX_BOTTLENECK_MAP.md`, `research/b731b1/RSIX_NEXT_RESEARCH_PLAN.md`.
- New isolated deliverables created by this stage: `research/b731b1/stage20_36/` only.

## 3. Evidence inspected
- Status/governance: `CURRENT_STATUS.md`, `governance/gateway.py`, `governance/guard.py`, `governance/governed_runner.py`, `governance/ledger.py`, `governance/models.py`, `governance/policy.py`, `governance/crypto.py`, `governance/verifier.py`.
- Campaign entrypoints: `run_campaign2.py`, `run_rsix.py`.
- Governed demo: `experiments/governed_campaign/governed_run_summary.json`, `experiments/governed_campaign/audit_ledger.jsonl`, `experiments/governed_campaign/generations/`.
- Historical campaign: `experiments/campaign2/compounding_g0_g10.json`, `experiments/campaign2/second_order_campaign2.json`, `experiments/campaign2/preregistration_campaign2.json`, `generations/G0..G10/`.
- Tests/report: `tests_governance/adversarial_test_report.json`.

## 4. Confirmed claims (scoped)
- Governed demo G0–G2 exists locally: schema `cain42.rsix.governed_run.v1`, generations=2, ledger_entries=46, ledger_verify=True, Merkle root recorded. Generations present: G0,G1,G2.
- Signed governance decisions/receipts demonstrated within governed demo scope (ledger+gateway+governor model). Adversarial governance tests reported 31/31 PASS (local report).
- Evaluation/adoption evidenced in governed demo (G1 mechanism adopted; G2 policy adopted; G2 sealed equals G1 per summary) and in historical campaign records.
- Lineage/generation snapshots present (G0–G10 historical; G0–G2 governed demo).
- Historical synthetic campaign shows measured G0->G1 gain then plateau: [('G0', 0.4584), ('G1', 0.5648), ('G2', 0.5648), ('G3', 0.5648), ('G4', 0.5648), ('G5', 0.5648), ('G6', 0.5648), ('G7', 0.5648), ('G8', 0.5648), ('G9', 0.5648), ('G10', 0.5723)].
- Second-order confirmatory (campaign2) is inconclusive: delta +0.00525, 95% CI [-0.02055, 0.03087], p=0.332 (n=30).

## 5. Corrected / withdrawn claims
- "Closed, governed improvement loop" — **withdraw/replace**: local governed demo G0–G2 only; full mechanically enforced RSI-X loop NOT ESTABLISHED.
- "Five generations" (governed) — **incorrect** for governed demo (actual G0–G2); G0–G10 is historical synthetic campaign evidence, separate.
- "World's first / fully governed RSI loop" — **unsubstantiated/overclaim**.
- "Inheritance" as causal/compounding proof — **not established** (lineage snapshots present only).
- "Published evidence" implying independent replication — **misleading**; independent external replications: 0.

## 6. Identified authorization bypasses / weaknesses
- B-01 HIGH: `run_campaign2.py` defines `_rsix_guard()` but never calls it; direct execution bypasses gateway/receipt/commit binding.
- B-02 HIGH: `run_rsix.py` guard blocks only when `RSIX_REQUIRE_GOVERNANCE=1` (default off); default direct execution bypasses gateway.
- B-03 HIGH: env-var gate can be unset/manipulated (same trust domain).
- B-04 HIGH: direct Python import/call of internal functions bypasses script guard.
- B-05 HIGH: alternate launchers/subprocesses not centrally forced through gateway.
- B-06 MEDIUM/HIGH: mutable local code; no runtime code-manifest binding enforced by default.
- B-07/B-08 MEDIUM: gateway receipt schema lacks commit/protocol/code-manifest binding; nonce is in-memory per process (durable ledger needed).
- B-09 MEDIUM: no OS-level sandbox/isolation for executed callable/workers.
- B-10 MEDIUM: research scripts (e.g. SO2) not gateway-bound.

## 7. Proposed enforcement architecture
Fail-closed single gateway boundary with mandatory preflight checks (repo, exact commit, frozen protocol hash, campaign identity, action type, approver signature, expiry, single-use nonce, execution receipt, independent verification). Separate proposal/approval/execution/evaluation/adoption/inheritance receipts. No self-authorization. Durable nonce ledger. Code-manifest binding. OS isolation recommended for strong claim. (Design only; not implemented.)

## 8. Remaining scientific limitations
- Second-order improvement inconclusive (underpowered + in-sample metric).
- No sustained compounding (G1–G9 plateau).
- No causal inheritance proof.
- No real-world transfer proof.
- No independent external replication (0).
- No HSM/multi-party key custody; no OS sandbox.
- Full RSI-X loop not established. AGI not established.

## 9. Deliverables and hashes
- `RSIX_CLAIM_EVIDENCE_MATRIX.md`
- `RSIX_CAMPAIGN_ENTRYPOINT_INVENTORY.md`
- `RSIX_GOVERNANCE_BYPASS_ANALYSIS.md`
- `RSIX_MECHANICAL_ENFORCEMENT_ARCHITECTURE.md`
- `RSIX_END_TO_END_CLOSURE_PROTOCOL.md`
- `RSIX_STAGE20_36_FINDINGS.md`
- `evidence_hashes.json`
- `MANIFEST.sha256` (this folder)

See `MANIFEST.sha256` for SHA-256 of deliverables.

## 10. Next highest-priority authorized action
**Authorized next (design/inspection already done):** implement governance binding for campaign entrypoints (Stage 20.37 / I1–I6) BUT this requires separate explicit authorization because it is a code change to protected repo. 
**Highest-priority authorized-without-code-change action now:** prepare a precise change proposal/PR spec for (a) making `_rsix_guard()` effective and mandatory by default in legacy entrypoints and (b) adding commit+protocol+manifest+nonce fields to receipt schema — as a reviewable design patch spec, not applied. 
Any code change, campaign run, policy change, merge, or publication requires explicit signed authorization/approval.
