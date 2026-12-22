# Phase 1 — Canonical Source of Truth Reconciliation (4F.13)

Date: 2026-12-22 (UTC, local operator session)
Status: **PARTIAL / NOT FROZEN / NOT AUTHORIZED**

## 1. Canonical branch/commit (declared for this scope)

- Canonical working branch: `stage19-full-rsi-closure-2026-12-22`
- Canonical remote: `origin` = `https://github.com/cainstudio/cain-42-rsi-x.git`
- Head at reconciliation: `5c1978e` (`4F.12: audited action inventory + adversarial bypass tests (scoped)`)
- Evidence: clean-clone local verification passed at 849308f for 4F.11 tests/verifier/tamper/runner-denial; 4F.12 tests pass locally (25/25).

## 2. Branch/implementation comparison

| Item | Observed | Canonical? | Notes |
|---|---|---|---|
| `stage19-full-rsi-closure-2026-12-22` | Contains Stage 19 audit + 4F.11/4F.12 governance work | **YES (this scope)** | Active evidence branch; pushed/verified |
| `origin/research/b731b1` | Older research line (`1d79e95`, G0-G5/SO2 prereg era); diverges before C4B/C4C/C4D/4F governance series | NO | Historical research branch; not governance-canonical |
| `main` / other campaign4f* branches | Earlier partial 4F attempts / audits | NO | Historical; not merged as canonical governance baseline |
| Ed25519 governance implementation | **NOT FOUND** in repo code/branches (`grep` only `.gitignore` mention) | N/A | No Ed25519 receipt implementation present; cannot be canonical here |
| HMAC-SHA256 receipt/gateway implementation | Present in `governance/` (4F.11/4F.12) and older campaign4f10/4f6 prototypes | **YES** (4F.11/4F.12) | Consistent with existing MCPGate/4F primitive style; local-file key custody |

## 3. Cryptographic implementation decision

- **Decision (scoped):** Use the HMAC-SHA256 receipt/gateway implementation in `governance/` as canonical for this repo's current audited scope.
- **Rationale:** It exists, is pushed, is tested (25 local adversarial/governance tests), is stdlib-only, matches prior repo primitives, and is wired into active runners. No Ed25519 implementation exists in this repo to reconcile.
- **Limitation:** HMAC is symmetric; key custody is local-file based (repo-inside keys rejected, missing key fails closed). This is **not** equivalent to HSM/KMS/independent signing service or external quorum approval.

## 4. Duplicated / conflicting / untracked components

- Duplicated/legacy governance prototypes (historical, not canonical): `experiments/campaign4f/execution_gate/runner_gate.py` (legacy non-HMAC), `experiments/campaign4f1/authorization_gate.py`, `experiments/campaign4f2/canonical_gate/*`, `experiments/campaign4f3/execution_boundary.py`, `experiments/campaign4f6/fail_closed_guard.py`, `experiments/campaign4f10/operation_auth.py` (untracked local prototype).
- Conflicting claims risk: older 4F status docs/report different bypass counts/suites; **do not aggregate counts across implementations**.
- Untracked preserved file: `experiments/campaign4f10/operation_auth.py` (left untouched; not canonical).

## 5. Baseline verification (reproducible, local)

- `python3 verification/offline_verifier.py --root .` → PASS (65 checks, 0 errors)
- `python3 verification/tamper_tests/tamper_test.py --root .` → PASS
- `PYTHONPATH=. python3 -m unittest discover -s tests/governance -v` → PASS (25/25)
- Direct import+call bypass check (no CAIN42_* auth env): `from run_campaign4_dev_pilot import main; main()` → denied (`AUTHORIZATION_REQUIRED_NO_RECEIPT`, exit 2). Confirms guarded-main import-call path is blocked for wired runners.
- Clean-clone local smoke (same machine, not external replication): PASS at 849308f (recorded in `experiments/campaign4f11/clean_clone_verification.json`).

## 6. Phase 1 verdict

- Canonical source of truth declared for audited scope: **YES** (`stage19-full-rsi-closure-2026-12-22@5c1978e`).
- Ed25519-vs-HMAC conflict resolved: **NO CONFLICT IN-REPO** (no Ed25519 implementation found).
- Test-count aggregation across implementations: **REJECTED**.
- Governance completeness / bypass elimination / external replication / RSI closure: **NOT ESTABLISHED**.
