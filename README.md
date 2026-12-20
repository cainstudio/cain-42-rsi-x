# FIRME AI — CAIN-42 Governed Recursive Improvement

**FIRME AI CORPORATION** is building governance infrastructure for recursive AI improvement.

**CAIN-42** is an experimental governed recursive-improvement research platform. It combines an evolving improvement lifecycle with authorization boundaries, execution controls, candidate evaluation, retention/rejection gates, generational provenance, and reproducible evidence.

**Architectural principle:** `NO AUTHORIZATION → NO EXECUTION.`  
**Research objective:** evaluate whether increasingly autonomous AI improvement can operate within explicit governance boundaries while preserving independent evaluation and verifiable evidence.

> **This README is the public evidence front door.** It distinguishes intended architecture from implemented, tested, published, partial, and unestablished capabilities. No evidence → no claim.

## Table of contents
- [Mission and identity](#mission-and-identity)
- [Current status](#current-status)
- [Architecture and ecosystem](#architecture-and-ecosystem)
- [Governed recursive improvement lifecycle](#governed-recursive-improvement-lifecycle)
- [42-stage program (roadmap)](#42-stage-program-roadmap)
- [Published stage evidence (1–4)](#published-stage-evidence-1-4)
- [Governance and security model](#governance-and-security-model)
- [RSI-X research evidence (existing)](#rsi-x-research-evidence-existing)
- [Scientific evidence status](#scientific-evidence-status)
- [Reproduce / verify](#reproduce--verify)
- [Evidence index and links](#evidence-index-and-links)
- [Claim boundaries](#claim-boundaries)

## Mission and identity

- **FIRME AI CORPORATION** — mission: build governance infrastructure for recursive AI improvement.
- **Why it matters:** as AI systems participate in improving AI systems, modification/execution/promotion must be controllable, auditable, authorized, and independently verifiable.
- **CAIN-42** — experimental research platform for governed recursive improvement (not a claimed AGI system; not a proven full RSI system).
- **Distinction:** AI capability development is different from governance infrastructure. CAIN-42 aims to make improvement claims inspectable, reproducible, and fail-closed.

## Current status

| Claim | Status |
|---|---|
| AGI | **NOT ESTABLISHED** |
| RSI | **EXPERIMENTAL** |
| Bounded RSI | **NOT ESTABLISHED** |
| Full RSI | **NOT ESTABLISHED** |
| Second-order RSI | **NOT ESTABLISHED** |
| Generational recursion | **NOT ESTABLISHED** |
| Universal governance enforcement | **NOT ESTABLISHED** |
| Independent external replications | **0** |

## Architecture and ecosystem

| Component | Intended role | Actual status |
|---|---|---|
| **CAIN Studio** | Hosted/managed governance + research environment | Positioning/partial product surface; not proof of universal runtime enforcement |
| **MCPGate** | Self-hosted, customer-controlled enforcement infrastructure | Separate project/component; integration not proven universal in this repo |
| **ClawX** | Local desktop assistant interface/approval layer | Separate project/component; not runtime-proven here |
| **CAIN-42 / RSI-X** | Experimental governed recursive-improvement research platform | This repo contains executable dev harnesses, campaign evidence, and bounded security prototypes |

**Architecture flow (intended):** `AGENT PROPOSES → CAIN DECIDES → MCPGATE ENFORCES → SYSTEM EXECUTES → EVIDENCE REMEMBERS`

Architectural positioning is not proof of universal runtime enforcement.

## Governed recursive improvement lifecycle

Intended lifecycle (target, not fully demonstrated):

1. **Discover** — identify a measurable weakness.
2. **Hypothesize** — formulate a testable improvement hypothesis.
3. **Invent & implement** — create a candidate improvement.
4. **Evaluate** — test against frozen criteria, equal-compute controls, untouched tasks.
5. **Retain/reject** — evidence-based decision.
6. **Inherit** — preserve accepted improvement + provenance.
7. **Repeat** — next cycle under enforceable governance.
8. **Improve the improver** — test whether improvement process improves.

**Distinction:** a scripted generation pipeline is not the same as a genuinely autonomous, self-directed recursive improvement loop. CAIN-42 currently has a scripted/partially connected dev loop (run_rsix.py/campaigns) — not a demonstrated autonomous closed RSI loop.

## 42-stage program (roadmap)

Roadmap groupings (not proof of completion):

| Stages | Block | Status |
|---:|---|---|
| 1–6 | Foundation and governance specification | **IN PROGRESS** (Stage 1 published; Stage 2–4 partial) |
| 7–12 | Enforceable governance | FUTURE / PARTIAL PROTOTYPES |
| 13–18 | Autonomous orchestration | FUTURE |
| 19–24 | Governed invention and evaluation | FUTURE |
| 25–30 | Recursive improvement | FUTURE |
| 31–36 | Repeated autonomous operation | FUTURE |
| 37–42 | Independent verification and final demonstration | FUTURE |

### Stage index (verified published)

| Stage | Title | Status | Evidence |
|---:|---|---|---|
| 1 | Foundation and governance specification | **PUBLISHED** | [stage_01](experiments/governed_rsi_42/stage_01/) on [branch](https://github.com/cainstudio/cain-42-rsi-x/tree/campaign-governed-rsi-stage1-2026-12-20) @ `507a9ff546aad04953e51874a78ad97b103367af` |
| 2 | Enforceable governance control plane | **PARTIAL** | [stage_02](experiments/governed_rsi_42/stage_02/) on [branch](https://github.com/cainstudio/cain-42-rsi-x/tree/campaign-governed-rsi-stage2-2026-12-20) @ `3a6de2a3928c65c6f3504d772b8bad8b62397d99` |
| 3 | Real lifecycle authorization | **PARTIAL** | [stage_03](experiments/governed_rsi_42/stage_03/) on [branch](https://github.com/cainstudio/cain-42-rsi-x/tree/campaign-governed-rsi-stage3-2026-12-20) @ `e928178edf4899fb27c1c718371c87d0c634f9d8` |
| 4 | Generation mutation governance | **PARTIAL** | [stage_04](experiments/governed_rsi_42/stage_04/) on [branch](https://github.com/cainstudio/cain-42-rsi-x/tree/campaign-governed-rsi-stage3-2026-12-20) @ `65ae422db8309d5e242d083e9c3baa3258b0f521` (same branch as Stage 3/5 commits) |
| 5 | Orchestration/preregistration governance | **PARTIAL (next verified increment)** | [stage_05](experiments/governed_rsi_42/stage_05/) on [branch](https://github.com/cainstudio/cain-42-rsi-x/tree/campaign-governed-rsi-stage3-2026-12-20) @ `65ae422db8309d5e242d083e9c3baa3258b0f521` |
| 6–42 | Remaining program | **FUTURE / NOT ESTABLISHED** | roadmap only (`experiments/governed_rsi_42/MASTER_42_STAGE_ROADMAP.md`) |

> Note: Stage 4 was previously reported as commit `13435bc...` on `campaign-governed-rsi-stage3-2026-12-20`; the branch HEAD also contains subsequent Stage 5 commit `65ae422...`. Links above point to the verified remote branch/commits.

## Published stage evidence (1-4)

### Stage 1 — Foundation and governance specification (PUBLISHED)
- **Objective:** baseline audit, architecture, threat model, acceptance criteria, 42-stage roadmap.
- **Implemented/tested:** Stage 1 docs + JSON inventory/matrix + SHA256 manifest; JSON validation PASS.
- **Establishes:** evidence-backed baseline and roadmap. **Does not establish:** enforcement, RSI validation.
- **Report:** [STAGE_01_REPORT.md](https://github.com/cainstudio/cain-42-rsi-x/blob/campaign-governed-rsi-stage1-2026-12-20/experiments/governed_rsi_42/STAGE_01_REPORT.md)

### Stage 2 — Enforceable governance control plane (PARTIAL)
- **Objective:** map real lifecycle ops and trust boundary.
- **Implemented:** 12-op lifecycle inventory + auth matrix; reproduced prior tests (ledger 6/6, 4F.12 10/10, 4F.13 7/7).
- **Result:** only promotion/rejection decision-record demo classified PROTECTED_AND_TESTED; 4F.14 same-privilege env/key/ledger redirection bypass confirmed.
- **Report:** [STAGE_02_REPORT.md](https://github.com/cainstudio/cain-42-rsi-x/blob/campaign-governed-rsi-stage2-2026-12-20/experiments/governed_rsi_42/stage_02/STAGE_02_REPORT.md)

### Stage 3 — Real lifecycle authorization (PARTIAL)
- **Objective:** protect a real `run_generation()` mutation.
- **Implemented:** guarded lineage write in `run_rsix.py` when `RSIX_REQUIRE_GUARDED_MUTATION=1` (HMAC-signed record + trusted key/ledger path + durable single-use consumption + target_state binding).
- **Tests:** 4/4 PASS (authorized, replay blocked, wrong binding blocked, bad signature blocked; state unchanged on rejects).
- **Unresolved:** only lineage write; no universal enforcement; same-privilege env risk remains.
- **Report:** [STAGE_03_REPORT.md](https://github.com/cainstudio/cain-42-rsi-x/blob/campaign-governed-rsi-stage3-2026-12-20/experiments/governed_rsi_42/stage_03/STAGE_03_REPORT.md)

### Stage 4 — Generation mutation governance (PARTIAL)
- **Objective:** extend guarded boundary to all `run_generation()` staged artifacts.
- **Implemented:** single guarded commit for config/policy/mechanism/candidates/policy_search/evaluation/selector_stats/invented files/lineage; missing auth fails closed before writes.
- **Tests:** Stage 3 4/4 PASS; no-auth guarded run PASS (`blocked=true`, `files_written=[]`).
- **Unresolved:** `run_all()` prereg write and other runners/paths not fully covered; default unguarded mode remains; same-privilege trust risk remains.
- **Report:** [STAGE_04_REPORT.md](https://github.com/cainstudio/cain-42-rsi-x/blob/campaign-governed-rsi-stage3-2026-12-20/experiments/governed_rsi_42/stage_04/STAGE_04_REPORT.md)

### Stage 5 — Orchestration/preregistration governance (PARTIAL)
- **Objective:** guard `run_all()` preregistration write and inventory entrypoints.
- **Implemented:** prereg write guarded in guarded mode; runner entry guard blocks without auth.
- **Unresolved:** multi-step auth budget design not implemented; exhaustive entrypoint inventory incomplete.
- **Report:** [STAGE_05_REPORT.md](https://github.com/cainstudio/cain-42-rsi-x/blob/campaign-governed-rsi-stage3-2026-12-20/experiments/governed_rsi_42/stage_05/STAGE_05_REPORT.md)

## Governance and security model

**Intended requirements:** trusted authorization, operation-level binding, single-use auth, replay resistance, expiry/revocation, trusted ledger, fail-closed mutations, before/after state verification, evaluator/holdout protection, promotion/rollback protection, provenance, recovery safety, adversarial testing, reproducible evidence, independent verification.

**Implemented (bounded):** fail-closed guard on 8 known runners (4F.6 line, 8/8); operation-level guard in `run_generation` staged commit when guarded mode on (4/4 + no-write test); prereg write guarded in guarded mode; durable SQLite ledger prototype (6/6); hardened signed-record path 7/7.

**Known limitations (explicit):** not every lifecycle operation protected; many runner entrypoints/indirect paths unprotected or unknown; default unguarded compatibility mode remains; same-privilege env/key/ledger redirection bypass risk remains (4F.14); no external key custody/OS isolation/independent approval; universal runtime enforcement NOT ESTABLISHED.

## RSI-X research evidence (existing)

### Main result summary (synthetic/dev harness; small sample)

| Result | Measurement | Notes |
|---|---:|---|
| Sealed solver quality G0 | 0.4584 | 5 seeds |
| Sealed solver quality G5 | 0.5648 | +0.1064 vs G0 (small sample) |
| Sealed solver quality G10 | 0.5723 | +0.00748 vs G5; plateau |
| Random-search control | 0.4441 | equal-compute/no-inheritance control |
| Second-order policy-yield delta (30 episodes) | +0.00525, 95% CI [-0.02055, 0.03087], p=0.332 | **INCONCLUSIVE / NOT SUPPORTED** |
| Cross-domain transfer (SCHED/ROUTE) | G0 0.5815, G5 0.7530, G10 0.7396 (random 0.5138) | synthetic; no post-G5 gain |

### Capability status

| Capability | Status |
|---|---|
| Solver improvement | PARTIAL (synthetic) |
| Better improver | IMPLEMENTED, NOT VALIDATED |
| Second-order RSI | INCONCLUSIVE / NOT SUPPORTED |
| Autonomous invention | PARTIAL |
| Generational inheritance | REPRODUCED LOCALLY |
| Sustained compounding | NOT ESTABLISHED |
| Cross-domain transfer | PARTIAL, SYNTHETIC |
| Public reproducibility | PARTIAL UNTIL EXTERNAL REPLICATION |

See [CURRENT_STATUS.md](CURRENT_STATUS.md), [EVIDENCE_INDEX.md](EVIDENCE_INDEX.md), [ACCEPTANCE_MATRIX.md](ACCEPTANCE_MATRIX.md), [LIMITATIONS.md](LIMITATIONS.md).

## Scientific evidence status

- Hashes/manifests/verifiers establish artifact integrity/reproducibility properties; they do **not** independently establish scientific truth.
- Local verifier/tamper PASS is not independent replication.
- Dev/synthetic improvements are not proof of general/recursive RSI.

**Status:** AGI NOT ESTABLISHED. FULL RSI NOT ESTABLISHED. SECOND-ORDER RSI NOT ESTABLISHED. GENERATIONAL RECURSION NOT ESTABLISHED. UNIVERSAL GOVERNANCE ENFORCEMENT NOT ESTABLISHED. INDEPENDENT EXTERNAL REPLICATIONS: 0.

## Reproduce / verify

```bash
python3 verification/offline_verifier.py --root .
python3 verification/tamper_tests/tamper_test.py --root .
```

Stage-specific tests (see reports): `python3 experiments/campaign4f10/test_auth_ledger.py`, `python3 experiments/campaign4f12/test_generation_promotion.py`, `python3 experiments/campaign4f13/tests/test_hardened.py`, `python3 experiments/governed_rsi_42/stage_03/tests/test_guarded_lineage_write.py`.

## Evidence index and links

- Repo: https://github.com/cainstudio/cain-42-rsi-x
- Evidence index: [EVIDENCE_INDEX.md](EVIDENCE_INDEX.md) / [EVIDENCE_INDEX_PUBLIC.md](EVIDENCE_INDEX_PUBLIC.md)
- Stage 1: https://github.com/cainstudio/cain-42-rsi-x/tree/campaign-governed-rsi-stage1-2026-12-20
- Stage 2: https://github.com/cainstudio/cain-42-rsi-x/tree/campaign-governed-rsi-stage2-2026-12-20
- Stage 3/4/5 evidence: https://github.com/cainstudio/cain-42-rsi-x/tree/campaign-governed-rsi-stage3-2026-12-20
- HEARTFORGE: https://github.com/cainstudio/cain-42-heartforge
- LSD: https://github.com/cainstudio/cain42-lsd-large-scale-discovery

## Claim boundaries

CAIN-42 demonstrates real research engineering and bounded prototype governance controls. It does **not** demonstrate AGI, full RSI, bounded RSI, second-order RSI, generational recursion, universal governance enforcement, or independent external replication. Every important claim should be read with its linked evidence and limitations.
