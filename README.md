# CAIN-42 — RSI-X Research (Public Evidence Home)

**Mission:** build a coordinated, evidence-driven research ecosystem that can demonstrably improve its own improvement process — and prove it with reproducible, auditable evidence.  
**Not a claim of AGI. Not a claim of closed-loop RSI.** This README is the public evidence index: what is demonstrated, what is not, and what comes next.

## Current scientific status (mandatory)

| Status | Value |
|---|---|
| AGI | **NOT ESTABLISHED** |
| RSI | **EXPERIMENTAL** |
| Bounded RSI | **NOT ESTABLISHED** |
| Full RSI | **NOT ESTABLISHED** |
| Second-order RSI | **NOT ESTABLISHED** |
| Recursive RSI | **NOT ESTABLISHED** |
| Independent external replication | **0** |

> Rule: **No evidence → no claim. No authorization → no protected execution. No independent replication → no claim of independent validation.**

## What this repository contains (executable / verifiable)

- **RSI-X v2 evidence bundle (published, verified):** `experiments/v2_evidence_driven_selfmod/` on branch `campaign4b-dev-evidence-2026-12-20` (evidence commit `ff761887…`, report `9ae1ccd…`, C4C addendum `60183b1…`). Offline verifier **65/65 PASS**; tamper test **PASS** (local session verification recorded in report).
- **Campaign 3/4/4B/4C dev evidence:** preregs, raw dev results, diagnostics, power analysis, instrumented pilots, scorecards (branches listed below). Negative/inconclusive results preserved.
- **Governance/security evidence (4F–4F.4):** evidence-graph verifier, research-controller validator, fail-closed auth gate tests (9/9 PASS), execution-path inventory, partial runner integration, adversarial audit reports.
- **Verifiers/tests:** `verification/offline_verifier.py`, tamper tests, campaign verifiers, `experiments/campaign4f1/tests/test_authorization_gate.py`, `experiments/campaign4f4/verify_campaign4f4.py`.

## Four-system architecture (intended roles vs actual status)

| System | Intended role | Actual status (evidence-backed) | Runtime-integrated closed loop? |
|---|---|---|---|
| **LSD Engine** | Discover limitations, unexplored spaces, testable hypotheses, candidate directions | **Source not available in this workspace/repo evidence; atlas/README references only (verify before claiming).** | **NO** |
| **HEARTFORGE** | Turn limitations into candidate mechanisms; disciplined experiments/failure analysis | Separate research package/history exists in ecosystem; **not a verified runtime-integrated loop with RSI-X in this repo** | **NO** |
| **RSI-X** | Orchestrate lifecycle: generation, evaluation, selection, inheritance, transfer, lineage, improvement-of-improvement | Executable dev experiments/bundles present (v2, C3/C4/4B/4C artifacts). Closed-loop self-improvement **not demonstrated** | **NO (target only)** |
| **CRYPTON** | Cryptographic evidence foundation: signed provenance, auth integrity, tamper-evident lineage, content-addressed artifacts | Hash manifests/SHA256SUMS, prereg hashes, tamper tests, HMAC auth gate prototype exist; **no unified operational CRYPTON service demonstrated** | **NO (partial primitives)** |

**Target architecture (NOT demonstrated as runtime-integrated):**  
`LSD DISCOVERS → HEARTFORGE INVENTS → RSI-X EVALUATES, SELECTS AND EVOLVES → CRYPTON VERIFIES AND PRESERVES → VERIFIED EVIDENCE RETURNS TO LSD.`

## Published RSI-X experimental evidence (reconciled)

| Result | Value (from raw/reported artifacts) | Classification |
|---|---:|---|
| RSI-X v2 G0→G5 (synthetic scope) | **+0.1064**, 95% CI **[+0.0296, +0.1833]**, p_one_sided 0.0 (n=5) | **Supported (synthetic scope only)** |
| RSI-X v2 second-order (G5 policy vs G0) | **+0.0350**, 95% CI **[-0.0040, +0.0738]**, p 0.04 | **INCONCLUSIVE @95%** |
| RSI-X v2 transfer (budget-shift) | **+0.2339** (G5−G0) | Reported, scope-qualified |
| RSI-X v2 cross-family transfer (SCHED/ROUTE) | **+0.2443** (G5 0.7401 vs random 0.5638) | Reported, synthetic-family only |
| C3 confirmatory G9−G0 | **+0.02126**, 95% CI **[-0.00907, +0.05019]**, p 0.08525 | **INCONCLUSIVE / within random range** (best random +0.02276) |
| C4 dev PDE−RPS (matched) | **+0.00278**, 95% CI **[-0.01256, +0.02299]**, win 0.4 | **REDESIGN_REQUIRED** |
| C4B dev PDE−RPS (instrumented) | **+0.00679**, 95% CI **[-0.01374, +0.03150]**, p 0.259, win 0.4 | **REDESIGN_REQUIRED** (shrinkage PDE 0.0283 vs RPS 0.0735 = diagnostic only) |
| C4C dev fresh holdout | PDE−RPS **-0.01809** CI [-0.03063,+0.00198]; PDE vs G0 +0.01829, RPS vs G0 +0.03638 | **REDESIGN_REQUIRED** (calibration improved, fresh performance worse) |

*Verify numbers against source JSON/CSV in the cited branches before external citation.*

## Negative / inconclusive / redesign-required (preserved)
- C3: selected policy inside random-policy range; no second-order proof.
- C4/C4B/C4C: no procedure-level superiority over matched random/baseline on fresh holdout; C4C shows calibration-fresh tradeoff.
- Promotion/inheritance/recursive RSI: **not demonstrated**.

## Campaign-by-campaign history (branches/commits)

| Campaign / package | Branch | Head commit (verified in-session) | Notes |
|---|---|---|---|
| v2 + C4/C4B/C4C dev evidence | `campaign4b-dev-evidence-2026-12-20` | `60183b1` (also `ff761887`, `9ae1ccd`) | v2 verifier/tamper PASS; C4/C4B/C4C REDESIGN |
| C4D control plane / evidence graph | `campaign4c-instrumented-discovery-2026-12-20` | `0b73cde` (remote head observed) / `8b1a7c6` cloned earlier | Graph verifier PASS (clean clone) |
| 4F repro/governance audit | `campaign4f-repro-audit-2026-12-20` | `541f3a9` | Clean-clone checks + adversarial controller tests |
| 4F.1 auth gate | `campaign4f1-auth-gate-2026-12-20` | `7eb6692` | HMAC gate 9/9 tests PASS |
| 4F.2 audit | `campaign4f2-system-integration-2026-12-20` | (see branch) | Execution-path inventory (23) |
| 4F.3 boundary integration | `campaign4f3-universal-execution-boundary-2026-12-20` | `6ec5608` (incl 4F.4 pkg) | 6/23 integrated; partial |
| 4F.4 scorecard | `campaign4f3-universal-execution-boundary-2026-12-20` | `6ec5608` | Honest security scorecard |
| This README consolidation | `cain42-master-public-evidence-readme-2026-12-20` | (this branch) | Evidence index + home page |

## Authorization / execution-boundary security (real state)

| Item | State |
|---|---|
| Canonical gate (HMAC, trusted key outside repo, hash/budget/expiry/revocation/approver) | **Implemented + 9/9 tests PASS** (`campaign4f1-auth-gate-2026-12-20`) |
| Integrated+syntax-ok runners | **6/23** (`run_rsix.py`, `run_campaign2.py`, `run_campaign3.py`, `experiments/campaign4b/run_campaign4b_dev_pilot_instrumented.py`, `experiments/campaign4c/run_campaign4c_dev.py`, `experiments/campaign4f1/run_experiment_gate.py`) |
| Runtime-adversarially tested protected paths | **2** (gate demo; run_rsix confirmatory blocked pre-exec) |
| Explicitly disabled fail-closed | **0** |
| Known unprotected paths | **~15** |
| Universal OS/infrastructure isolation | **NO** (application-level only) |
| Promotion/inheritance/research-memory/evidence-registry protection | **NOT INTEGRATED** |
| Atomic authorization consumption | **NO** |
| Operational external key custody / independent approval | **BLOCKED** |

**Difference:** a passing gate test ≠ universal system protection. No authorization → no protected execution (only where enforced).

## Evidence integrity / reproduction

- v2 bundle: `python3 experiments/v2_evidence_driven_selfmod/verification/offline_verifier.py --root experiments/v2_evidence_driven_selfmod` and tamper test (on evidence branch).
- Gate tests: `python3 experiments/campaign4f1/tests/test_authorization_gate.py` (on 4F.1 branch).
- 4F.4 verifier: `python3 experiments/campaign4f4/verify_campaign4f4.py` (on 4F.3 branch).
- 4D evidence graph verifier: `python3 experiments/campaign4d/EVIDENCE_GRAPH_VERIFIER.py` (on C4D branch).

See `docs/evidence_index/CLAIM_EVIDENCE_INDEX.md` for claim→artifact mapping.

## Next milestone (proposed, not executed)
- **C4D-FRESH dev study (proposed):** compare random vs reliability-first selection vs frozen baseline; matched compute; untouched transfer-family holdouts; preregistered decision gate. Planning estimate ~73–80 paired trials (MDE 0.02, SD ~0.068) — **requires verification/power analysis**. Outcomes: fresh-holdout gain, P(beat baseline), calibration, transfer, regressions, full lineage. **No confirmatory run without dev-gate pass + separate explicit authorization.**

## Known limitations
- Synthetic/scope-limited evidence; no real-world transfer proof.
- Second-order/recursive RSI not established; procedure-level superiority not shown.
- Four-system runtime closed loop not demonstrated (LSD source missing; HEARTFORGE/CRYPTON not runtime-integrated).
- Security enforcement incomplete; no external key custody; no independent external replication.

## How to inspect
```bash
git clone https://github.com/cainstudio/cain-42-rsi-x.git
git fetch --all
# inspect evidence branches listed above
```

## Claim boundaries
Engineering progress is recorded; scientific proof requires preregistered, reproducible, independently replicated evidence. Failures are preserved.

**Status:** AGI NOT ESTABLISHED. RSI EXPERIMENTAL. BOUNDED/FULL/SECOND-ORDER/RECURSIVE RSI NOT ESTABLISHED. INDEPENDENT EXTERNAL REPLICATION: 0.
