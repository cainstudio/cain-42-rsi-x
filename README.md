# CAIN-42 — RSI-X Research (Public Evidence Home)

**Mission:** build a coordinated, evidence-driven research ecosystem that can demonstrably improve its own improvement process — and prove it with reproducible, auditable evidence.  
**Not a claim of AGI. Not a claim of closed-loop RSI.** This is the public evidence home: what is demonstrated, what is not, and what comes next.

## Live scientific status

| Status | Value |
|---|---|
| AGI | **NOT ESTABLISHED** |
| RSI | **EXPERIMENTAL** |
| Bounded RSI | **NOT ESTABLISHED** |
| Full RSI | **NOT ESTABLISHED** |
| Second-order RSI | **NOT ESTABLISHED** |
| Recursive RSI | **NOT ESTABLISHED** |
| Independent external replication | **0** |

> **No evidence → no claim. No authorization → no protected execution. No independent replication → no claim of independent validation.**

## Central RSI research problem (unresolved)

CAIN-42 has **not yet demonstrated** that its candidate-discovery and improvement-selection process reliably outperforms matched random search and a frozen baseline on fresh, previously unseen evaluations under matched compute. This is the prerequisite for stronger second-order/recursive RSI claims.

## What currently works / is executable
- RSI-X v2 evidence bundle (offline verifier 65/65 PASS, tamper PASS — session-verified; see evidence branch).
- Campaign 4B/4C/4D-FRESH dev artifacts, preregs, lifecycle schemas, verifiers (dev-only where stated).
- 4F.1 HMAC authorization gate tests (9/9 PASS, component-level).
- Evidence graph verifier / reproducibility audit scripts (clean-clone PASS for limited scope).

## Four-system architecture (target vs reality)

| System | Intended role | Verified implementation/status | Remaining limitations |
|---|---|---|---|
| **LSD Engine** | Limitation discovery, unexplored spaces, hypotheses, candidate directions | Source absent in audited workspace/repo evidence; references only | No executable integration verified |
| **HEARTFORGE** | Invention/candidate improvement, failure-driven learning | Separate ecosystem package; not runtime-integrated with RSI-X here | Integration unverified |
| **RSI-X** | Orchestration, evaluation, selection, lineage, inheritance, transfer | Executable dev experiments/bundles/verifiers present | No proven closed-loop/recursive RSI |
| **CRYPTON** | Provenance, authorization integrity, tamper-evident lineage | SHA-256 manifests, prereg hashes, tamper tests, HMAC gate prototype | No unified operational service/external key custody |

**Target (NOT demonstrated as runtime-integrated):** `LSD DISCOVERS → HEARTFORGE INVENTS → RSI-X EVALUATES, SELECTS AND EVOLVES → CRYPTON VERIFIES AND PRESERVES → VERIFIED EVIDENCE RETURNS TO LSD.`

## Published RSI-X evidence (reconciled)

| Result | Value (source artifact) | Classification |
|---|---:|---|
| RSI-X v2 G0→G5 (synthetic scope) | +0.1064, 95% CI [+0.0296,+0.1833], p_one_sided 0.0 (n=5) | Supported (synthetic scope only) |
| RSI-X v2 second-order | +0.0350, 95% CI [-0.0040,+0.0738], p 0.04 | INCONCLUSIVE @95% |
| RSI-X v2 transfer (budget-shift / cross-family) | +0.2339 / +0.2443 (synthetic families) | Reported, scope-qualified |
| C3 confirmatory G9−G0 | +0.02126, 95% CI [-0.00907,+0.05019], p 0.08525 | INCONCLUSIVE / within random range |
| C4 dev PDE−RPS (matched) | +0.00278, 95% CI [-0.01256,+0.02299], win 0.4 | REDESIGN_REQUIRED |
| C4B dev instrumented PDE−RPS | +0.00679, 95% CI [-0.01374,+0.03150], p 0.259, win 0.4 | REDESIGN_REQUIRED (calibration diagnostic only) |
| C4C fresh holdout | PDE−RPS -0.01809 CI [-0.03063,+0.00198]; PDE vs G0 +0.01829, RPS vs G0 +0.03638 | REDESIGN_REQUIRED |

## Campaign 4B — development results (N=40 paired trials, frozen prereg hash `339304da58ed364d444d1adf6db1cd925fb5bc6762e06bea7614b89032bad095`)

| Procedure | Mean |
|---|---:|
| Frozen baseline | 0.1626 |
| Guided | 0.1733 |
| Random | 0.1570 |
| Reliability-first | 0.1775 |

| Comparison | Delta | 95% CI | p (reported) |
|---|---:|---:|---:|
| Reliability-first vs baseline | +0.01496 | [-0.01305, +0.04320] | one-sided 0.1495 / two-sided ~0.299 |
| Reliability-first vs random | +0.02054 | [-0.00344, +0.04327] | one-sided 0.0484 / two-sided ~0.097 |
| Guided vs random | +0.01633 | [-0.00848, +0.04158] | one-sided 0.1018 / two-sided ~0.204 |
| Guided vs baseline | +0.01076 | [-0.01368, +0.03522] | one-sided 0.1941 / two-sided ~0.388 |
| Random vs baseline | -0.00557 | [-0.02678, +0.01511] | one-sided 0.6869 / two-sided ~0.626 |
| Reliability-first vs guided | +0.00420 | [-0.01935, +0.02792] | (see audit JSON) |

*Recomputed values from `experiments/campaign4g/CAMPAIGN4B_STAT_AUDIT.json` (N=40, commit `159c65a`).* **Interpretation:** one-sided p<0.05 for rel-vs-random does **not** establish robust baseline-beating improvement; CI crosses 0 and MDE +0.02 not reliably exceeded. Result remains **inconclusive / no promotion**.

Promotion record (reported): 17 promoted, 23 rejected (16 below baseline, 4 degradation, 2 uncertain, 1 insufficient). `DEV_NOT_CONFIRMED_NO_PROMOTION`.

## Campaign 4G — statistical audit & failure analysis (dev-only)
- Branch: `campaign4c-instrumented-discovery-2026-12-20` | Commit: `159c65a2cda0892c4d773bea1c77b7aa277f2ef1`
- Artifacts: `experiments/campaign4g/CAMPAIGN4B_STAT_AUDIT.json`, `CAMPAIGN4G_PREREG_DRAFT.json`, `CAMPAIGN4B_FAILURE_TAXONOMY.md`, `SHA256SUMS.txt`
- Purpose: recompute C4B stats from raw, clarify one-sided vs two-sided, document failure taxonomy. No compute launched.

## Campaign 4D-FRESH — frozen development preregistration (NOT EXECUTED)

```text
STATUS: FROZEN DEVELOPMENT PREREGISTRATION
EXECUTION: NOT STARTED
CONFIRMATORY RUN: NOT AUTHORIZED
TRANSFER HOLDOUT: NOT ACCESSED
PROMOTION: NOT GRANTED
```
- Branch: `campaign4d-fresh-dev-freeze-2026-12-20` | Commit: `cf4c734f7690fc94c4d1b626694e55e276e83528`
- Prereg: `experiments/campaign4d_fresh/C4D_FRESH_DEV_PREREGISTRATION.json`
- Prereg SHA-256: `e1222f779eeda2935a25b6c16bd74faf8ca507370807e5322d12aca9f4e1e793`
- Arms: frozen baseline, matched random, RPS, conservative-LCB. Primary: paired fresh improvement vs baseline. MDE +0.02. Planned >=72 paired episodes (SD 0.067828, alpha 0.05 one-sided, power 0.80) — **planning estimate only**. Protected SCHED/ROUTE one-time gate. Full lifecycle + false-promotion (numerator/denominator/uncertainty). Gates A–H. Any fail/inconclusive => NO PROMOTION.

## The eight promotion gates
A. Statistical integrity. B. Baseline improvement (LCB > MDE). C. Matched-random superiority. D. Protected transfer/non-regression. E. Reliability/false-promotion control. F. Matched-compute fairness. G. Reproducibility/evidence integrity. H. Inheritance/generational validation. Passing dev gates only permits preparing a separate confirmatory package — **not confirmatory execution**.

## Authorization / execution-boundary reality (4F series)
- HMAC auth gate: implemented, 9/9 tests PASS (component). 
- Integrated+syntax-ok runners: 6/23; runtime-adversarially tested: 2. 0 disabled fail-closed. ~15 known unprotected. No OS isolation. No atomic consume. No operational external key custody/independent approval.
- Gate test PASS ≠ universal enforcement.

## Negative / inconclusive (preserved)
C3 within random range; C4/C4B/C4C REDESIGN_REQUIRED; 4B not baseline-beating by preregistered MDE/CI; no second-order/recursive RSI; no promotion.

## Reproduction (examples)
```bash
git fetch --all
git checkout campaign4b-dev-evidence-2026-12-20
python3 experiments/v2_evidence_driven_selfmod/verification/offline_verifier.py --root experiments/v2_evidence_driven_selfmod
# gate tests
git checkout campaign4f1-auth-gate-2026-12-20
python3 experiments/campaign4f1/tests/test_authorization_gate.py
```

## Next milestone (authorized work only; no compute/holdout access now)
Verify C4D-FRESH implementation completeness, lifecycle instrumentation, false-promotion calc, synthetic known-answer analysis validation, compute/seed matching, prereg integrity, auditable execution plan. **No experiment launch. No holdout access.**

## Evidence navigation
- Full claim→artifact index: [docs/evidence_index/CLAIM_EVIDENCE_INDEX.md](docs/evidence_index/CLAIM_EVIDENCE_INDEX.md)
- Campaign 4B raw: `experiments/campaign4b/dev_trials.json`, `dev_summary.json` (on `campaign4c-instrumented-discovery-2026-12-20`)
- Campaign 4G audit: `experiments/campaign4g/CAMPAIGN4B_STAT_AUDIT.json` (same branch)
- C4D-FRESH prereg: `experiments/campaign4d_fresh/C4D_FRESH_DEV_PREREGISTRATION.json` (on `campaign4d-fresh-dev-freeze-2026-12-20`)

## Claim boundaries
AGI NOT ESTABLISHED. RSI EXPERIMENTAL. BOUNDED/FULL/SECOND-ORDER/RECURSIVE RSI NOT ESTABLISHED. INDEPENDENT EXTERNAL REPLICATION: 0. Same-operator reproduction ≠ independent replication.
