# CAIN-42 / RSI-X — Public Research Evidence Home

**CAIN-42** is a research program exploring whether AI improvement processes can be measured, audited, and (only when evidence supports it) improved recursively. This repository is the public evidence home for **RSI-X** (recursive self-improvement experiments) and the surrounding CAIN-42 research components.

> **This README shows the real CAIN-42, not the CAIN-42 we hope to have built.**  
> No evidence → no claim. No authorization → no protected execution. No independent replication → no claim of independent validation.

## 1) Current scientific status (mandatory)

| Claim | Status |
|---|---|
| AGI | **NOT ESTABLISHED** |
| RSI | **EXPERIMENTAL** |
| Bounded RSI | **NOT ESTABLISHED** |
| Full RSI | **NOT ESTABLISHED** |
| Second-order RSI | **NOT ESTABLISHED** |
| Recursive RSI | **NOT ESTABLISHED** |
| Independent external replications | **0** |

Engineering progress is not scientific proof. A passing verifier proves artifact/protocol integrity where scoped, not scientific truth or independent replication.

## 2) What this repository is

- **RSI-X**: executable experiment harnesses, candidate generation/selection, evaluation, lineage artifacts, verifiers, and campaign reports.
- **Public evidence**: preregistrations, raw/dev results, manifests/checksums, verifiers, audits, and negative/inconclusive outcomes.
- **Not this repo's claim**: a production AGI, a proven closed-loop self-improving system, or independent external replication.

## 3) Four-system architecture (intended roles vs actual status)

| System | Intended role | Actual status (verified/known) | Runtime-integrated closed loop? |
|---|---|---|---|
| **LSD Engine** | Discover limitations, unexplored spaces, testable hypotheses, candidate research directions. | **Source not present in this workspace/repo evidence set**; atlas README references only. Not executable/tested here. | **NO** |
| **HEARTFORGE** | Turn limitations into candidate mechanisms; run controlled comparisons; learn from failures. | Separate research package/evidence exists in broader CAIN-42 workspace; not a verified runtime-integrated loop with RSI-X in this repo. | **NO** |
| **RSI-X** | Orchestrate lifecycle: generate/evaluate/select/inherit/transfer/track lineage; test improvement-of-improvement. | **Executable dev experiments present** (G0–G10/v2 campaigns, C3/C4/C4B/C4C/4D-4F artifacts on published branches). | **PARTIAL (research harness only)** |
| **CRYPTON** | Cryptographic evidence/trust: signed provenance, authorization integrity, tamper-evident lineage, content-addressed artifacts. | Hash manifests/checksums/prereg hashes exist; minimal HMAC auth-gate prototypes tested; **no unified operational CRYPTON service / external key custody**. | **NO** |

**Target architecture (label: NOT demonstrated as runtime-integrated):**  
`LSD DISCOVERS → HEARTFORGE INVENTS → RSI-X EVALUATES, SELECTS AND EVOLVES → CRYPTON VERIFIES AND PRESERVES → VERIFIED EVIDENCE RETURNS TO LSD.`

## 4) What currently works (executable / verified)

- RSI-X v2 evidence bundle verifier (reported/published on campaign4b branch): 65/65 checks PASS for v2 bundle verifier (see branch evidence). Top-level README checksum mismatch was identified as packaging integrity issue where reported.
- Campaign 3 measurement-fix audit: `use_all_seeds` preserves legacy default (False); C3 repro matched saved results (same-operator clean checkout). 
- Campaign 4/4B/4C dev experiments: runnable scripts/results/manifests published on research branches (dev-only; not confirmatory).
- Campaign 4D control-plane artifacts: recovery inventory, evidence graph + verifier, fail-closed controller (registry-level), resource plan.
- Campaign 4F clean-checkout reproducibility audit (same operator): C3 verifier PASS, C4C verifier PASS after SHA256SUMS packaging fix, graph/controller verifiers PASS; adversarial controller tests 6/6 PASS.
- Campaign 4F.1/4F.3 gate prototypes: HMAC gate and execution boundary module adversarial tests PASS at gate level (10/10 for 4F.3 boundary module). **Gate-level test ≠ system-wide enforcement.**

## 5) Published RSI-X evidence (scope-qualified)

| Evidence | Result (verify from artifact) | Scope / verdict |
|---|---|---|
| RSI-X v2 G0→G5 | +0.106428 (95% CI [+0.029574, +0.183282], n=5 seeds) | **Supported within reported synthetic evaluation scope** |
| RSI-X v2 second-order | +0.035042 (95% CI [-0.003952, +0.073828], p=0.04) | **INCONCLUSIVE / NOT SUPPORTED** |
| RSI-X v2 transfer (G5−G0) | +0.233897 (`transfer_g5_minus_g0` in summary) | Positive signal; scope-qualified; not general transfer proof |
| Campaign 3 (G9 vs G0, improved measurement) | +0.021264 (95% CI [-0.009066, +0.050186], p=0.08525, N=20) | **INCONCLUSIVE / NOT SUPPORTED**; selected within random-policy range |
| Campaign 4 dev (local, matched budget) | guided worse than random holdout delta -0.01406 (CI [-0.04360,+0.01181], N=10) | **NO CREDIBLE ADVANTAGE / REDESIGN** |
| Campaign 4B instrumented (N=5) | PDE−RPS +0.00679 (CI [-0.01374,+0.03150], p=0.259) | **REDESIGN** (diagnostic only) |
| Campaign 4B frozen dev (N=20, prereg hash 339304da...) | rel−base +0.01527 (CI [-0.01501,+0.04770]); rel−random +0.02604 (CI [-0.00497,+0.05423]); 10 promoted/10 rejected | **DEV_NOT_CONFIRMED_NO_PROMOTION** |
| Campaign 4C dev (N=5) | failure-conditioned did not beat random on holdout | **REDESIGN/INSUFFICIENT_EVIDENCE** |

*All numbers must be reconciled against raw artifacts before external citation.*

## 6) Negative / inconclusive / redesign-required results (preserved)

- Second-order RSI: inconclusive (C2/C3 and v2). 
- Policy selection can fall within random-policy range (C3 null control).
- Guided discovery did not reliably beat matched random search (C4 local dev).
- C4B reliability-first dev signal not confirmatory (CI crosses 0; gate unvalidated on real labeled outcomes).
- C4C failure-conditioned v1 no advantage vs random (small N).
- No confirmatory promotion. No recursive multi-generation improvement demonstrated.

## 7) Security / authorization reality (Campaign 4F.1–4F.4)

| Item | Status |
|---|---|
| HMAC auth gate prototype (4F1) | Implemented; gate-level tests pass |
| Execution boundary module (4F3) | Implemented; 10/10 adversarial gate tests pass |
| System-wide runner enforcement | **NOT COMPLETE** (known compute runners unprotected) |
| Atomic durable auth consumption | **NO** |
| Operational external key custody / independent approval | **NO (BLOCKED)** |
| OS-level isolation | **NO** |
| Promotion/inheritance/research-memory/evidence-registry mutation gating | **PARTIAL/UNKNOWN** |

Gate-level pass ≠ universal protection. See `experiments/campaign4f4/CAMPAIGN4F4_REPORT.md` on 4F.4 branch.

## 8) Campaign history (public branches/commits)

| Milestone | Branch / commit (verify) |
|---|---|
| Main baseline | `main @ f988c64a53a5eb7a889e51b28d03ff35df29a4c9` |
| v2/C4B evidence package | `campaign4b-dev-evidence-2026-12-20 @ 9ae1ccd0048c58e809d1d6edb5be5c08b837cb8d` (remote verified) |
| C3/C4/C4B/4C/4D/4F dev + governance artifacts | `campaign4c-instrumented-discovery-2026-12-20 @ 505ebe36f1368ed622ebf473afc97eea879ff1fb` |
| 4F repro audit | `campaign4f-repro-audit-2026-12-20 @ 541f3a9b859a3e5f0f32e112e91a8720cf4c054a` |
| 4F.1 HMAC gate | `campaign4f1-auth-gate-2026-12-20 @ 7eb669292d056ccc594a76ed54bec6dc6d96a337` |
| 4F.2/4F.3/4F.4 partial audits | see corresponding `campaign4f2/4f3/4f4` branches (partial/blocked) |

## 9) Reproduction (same-operator; not independent replication)

```bash
git clone https://github.com/cainstudio/cain-42-rsi-x.git
cd cain-42-rsi-x
git checkout campaign4c-instrumented-discovery-2026-12-20
python3 scripts/verify_campaign3.py
python3 experiments/campaign4c/verify_campaign4c.py
python3 experiments/campaign4d/EVIDENCE_GRAPH_VERIFIER.py
python3 experiments/campaign4d/RESEARCH_CONTROLLER.py validate --registry experiments/campaign4d/EXPERIMENT_STATE_REGISTRY.json --evidence experiments/campaign4d/EVIDENCE_GRAPH.json
```

For v2 bundle: checkout `campaign4b-dev-evidence-2026-12-20` and run `python3 experiments/v2_evidence_driven_selfmod/verification/offline_verifier.py --root experiments/v2_evidence_driven_selfmod`.

## 10) Known limitations / blockers

- No closed-loop LSD→HEARTFORGE→RSI-X→CRYPTON runtime integration.
- LSD Engine source missing in this workspace.
- No operational CRYPTON signing/key-custody service.
- No confirmatory promotion; second-order/recursive RSI not established.
- Promotion gate false-promotion rate not validated on real labeled outcomes.
- No independent external replication (0).
- Security enforcement not system-wide.

## 11) Next defensible milestone (proposal only; NOT executed)

Pre-registered **development** study (no confirmatory): random vs conservative/reliability-first selection, frozen baseline, matched compute, untouched transfer-family holdout, preregistered gate. Planning estimate ~73–80 paired trials for MDE 0.02 (SD ~0.068–0.072), alpha 0.05 one-sided, power 0.8 — verify by power analysis before freeze. Confirmatory package requires separate explicit authorization and passing dev/transfer/gate criteria.

## 12) Evidence index

See `EVIDENCE_INDEX_PUBLIC.md` (this branch) for claim→artifact mapping. Also see branch-specific evidence indexes (`EVIDENCE_INDEX.md`, `experiments/CAMPAIGN4_EVIDENCE_INDEX.md`) on evidence branches.

## Claim boundaries

CAIN-42 demonstrates real research engineering and measured dev signals in scoped settings. It does **not** demonstrate AGI, full RSI, bounded RSI, second-order RSI, recursive RSI, or independent external validation. Any stronger claim requires new qualifying evidence.
