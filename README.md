# CAIN-42 RSI-X

## Recursive Self-Improvement Research

**Firme AI** is a corporation dedicated to the advancement of AI improving AI. CAIN-42 is its research system for studying recursive self-improvement (RSI). CAIN-42 uses RSI daily.

**AGI: NOT ESTABLISHED**  
**RSI: EXPERIMENTAL**  
**FULL RSI: NOT ESTABLISHED**

This repository is the public evidence headquarters for the CAIN-42 RSI-X research package (local evidence package published to GitHub). It contains source code, G0–G10 generation snapshots, invention provenance, preregistrations, raw/summary results, controls/ablations, failures, and verification tools.

**Current generation reached:** `G10` (experimental; generation number is not proof of compounding).  
**Independent external replications:** `0` (none documented).  
**Local verification (not independent replication):** offline verifier PASS (65 checks, 0 errors) and tamper tests PASS (3/3 detections) on the local package (2026-12-19). See [REPRODUCIBILITY.md](REPRODUCIBILITY.md).

## Research status summary (evidence-backed)

| Capability | Current evidence-backed status | Primary evidence |
|---|---|---|
| Solver improvement | **PARTIAL** | [G0-G10 comparison](results/statistics/generational_comparison_g0_g10.json), [Campaign 2 report](reports/CAMPAIGN2_REPORT.md) |
| Better improver | **IMPLEMENTED, NOT VALIDATED** | [improver source](improver/), [second-order 30-episode test](experiments/campaign2/second_order_campaign2.json) |
| Second-order RSI | **INCONCLUSIVE / NOT SUPPORTED** | [second-order 30-episode test](experiments/campaign2/second_order_campaign2.json) (CI crosses 0) |
| Autonomous invention | **PARTIAL** | [invention engine](improver/invention_engine/invent.py), [provenance](inventions/INVENTION_PROVENANCE.json), [candidates](inventions/candidates/) |
| Generational inheritance | **REPRODUCED LOCALLY** | [generations G0-G10](generations/), [lineage checks](verification/offline_verifier.py), [inheritance ablation](results/ablations/no_inheritance_ablation.json) |
| Sustained compounding | **NOT ESTABLISHED** | [compounding G0-G10](experiments/campaign2/compounding_g0_g10.json) (gain then plateau; small late gain) |
| Cross-domain transfer | **PARTIAL, SYNTHETIC** | [cross-domain transfer](experiments/campaign2/cross_domain_transfer.json), [original transfer](experiments/transfer/transfer_results.json) |
| Autonomous research | **PARTIAL** | [plateau diagnosis](reports/PLATEAU_DIAGNOSIS.md), [preregistration](experiments/campaign2/preregistration_campaign2.json), [PS1 objective repair](experiments/ps1_objective_repair/ps1_results.json) |
| Public reproducibility | **PARTIAL UNTIL EXTERNAL REPLICATION** | [offline verifier](verification/offline_verifier.py), [tamper tests](verification/tamper_tests/tamper_test.py), [checksums](verification/SHA256SUMS.txt) |

## Strongest measured results (synthetic, small-sample; read with uncertainty)

All results below are from the included synthetic harness (constructed REPAIR/MATH/CAUSAL and SCHED/ROUTE task families), not real-world benchmarks. Sample sizes are small (5 evaluation seeds for sealed metrics; 30 confirmatory meta-episodes for second-order).

| Result | Measurement | Notes / controls |
|---|---:|---|
| Sealed solver quality (G0) | 0.4584 | original sealed suite, 5 seeds [11,22,33,44,55] |
| Sealed solver quality (G5) | 0.5648 | +0.1064 vs G0 (bootstrap p=0.0000, small sample) |
| Sealed solver quality (G10) | 0.5723 | +0.00748 vs G5; +0.1139 vs G0; plateau dominates |
| Random-search control (same per-gen budget, no inheritance) | 0.4441 | [equal-compute control](experiments/equal_compute/random_search_control.json) |
| Second-order policy-yield delta (selected post-G5 vs G0, 30 episodes) | +0.00525, 95% CI [-0.02055, 0.03087], p=0.332 | **INCONCLUSIVE / NOT SUPPORTED** (CI crosses 0) |
| Original transfer (unseen split/budget shift, synthetic) | G0 0.4853 → G5 0.7192 (random 0.4999) | same synthetic family, distribution shift |
| Cross-domain transfer (SCHED/ROUTE synthetic families) | G0 0.5815, G5 0.7530, G10 0.7396 (random 0.5138) | different synthetic families; no post-G5 gain |

## Central unresolved scientific question

**Can RSI-X independently improve its own improvement process, demonstrate that improvement under equal-compute controls, and repeatedly inherit further validated improvements?**

**Current answer: NOT ESTABLISHED.**

## December 18–20, 2026: improver studies on the Los Angeles node (preregistered, drand-seeded)

These studies ask one question: **does changing the *improver* (the rule that decides which self-invented library entries are kept) produce a better lineage than giving plain search the same compute?** Each one froze its plan before a public drand round produced the seeds; PGATE-1 and PGATE-2 were pushed to GitHub *before* that round (server-side timestamp). All code is in [`cainstudio/cain43-rsi-improver-001`](https://github.com/cainstudio/cain43-rsi-improver-001), standard library only.

| Study | Improver change (G0 → G1) | Worlds | Result vs matched-compute search | Harm on unfamiliar tasks | Outer promotion gate | Evidence |
|---|---|---|---|---|---|---|
| **LIB-1** | none (baseline: batch gate) | 32 | −0.020 [−0.091, +0.056] — **not supported** | **yes**: unseen −0.200, structural −0.061 | REJECT (retrospective) | [REPORT](https://github.com/cainstudio/cain43-rsi-improver-001/blob/la-lib1-90ab58/REPORT.md) · `d5005f4` |
| **PGATE-1** | cost-aware gate (probe re-solves + pruning) | 32 | −0.239 [−0.280, −0.198], 0/32 wins — **not supported** | structural harm removed (+0.061 vs LIB-1), but only by inventing ~1 entry at 3.5× invention compute | **REJECT** (3/7 criteria fail) | [REPORT](https://github.com/cainstudio/cain43-rsi-improver-001/blob/la-pgate1-90ab58/pgate1/REPORT.md) · `758e3d4` |
| **PGATE-2** | zero-solve search-cost gate (LIB_MDL); bounded macro scheduling (LIB_SCHED) | 64 | LIB_MDL **+0.088 [+0.038, +0.137], 41/64 — supported** (first in this series; but its control gets a smaller extra budget, and in absolute terms it stays below LIB-1's matched search, 0.345 vs 0.360). LIB_SCHED −0.057 — not supported | **yes**: structural −0.047 (LCB −0.062), unseen −0.170 | **REJECT both** (MDL fails 2/7, SCHED 3/6) | [REPORT](https://github.com/cainstudio/cain43-rsi-improver-001/blob/la-pgate1-90ab58/pgate2/REPORT.md) · `3747373` |

Verify them (the offline verifier checks integrity only, not scientific validity; its Merkle root is unsigned, so the anchor `generation_id` must come from an external record such as the commit message; it is independent of CRYPTON, whose source is private):
```bash
git clone https://github.com/cainstudio/cain43-rsi-improver-001 && cd cain43-rsi-improver-001
git checkout la-pgate1-90ab58
python3 -I -B evidence_verifier/offline_verify.py pgate2 --expect-generation 52d8e5263cd2903c0141e5ceaf592c585ae0ee712e2bf3a7d810e9ce24c82a6a   # 17 integrity checks, <0.1 s, offline
python3 -I -B evidence_verifier/lineage_verify.py .     # LIB-1 -> PGATE-1 -> PGATE-2 chain, commits, anchors, decisions
python3 -I -B pgate2/verify.py --rerun 4 --tamper       # seeds from drand, analysis recomputed, 4 worlds re-run byte-identically, 10 forgeries
```

**Development-only work (not confirmatory):** promotion gate v2 (19/19 tests), improver v1 (10/10) and v2 with FailureMemory / TransferFirstSelector / UncertaintyAwareDecision (15/15), a four-decision v1-vs-v2 comparison, the PGATE-1 failure taxonomy and the IMPROVER-CMP-1 preregistration (**DRAFT_NOT_FROZEN**): [branch `la-rsix-evolution-phase1-4`](https://github.com/cainstudio/cain43-rsi-improver-001/tree/la-rsix-evolution-phase1-4/rsix-evolution-2026-12-20) (`bd1ebef`, files individually browsable, remote hashes checked). Tests and manifests re-run on 2026-12-20 reproduce those counts. Caveat: an audit on the same day showed that package's `verify_evidence.py` accepts forged packages whose manifest is regenerated, so "manifest OK" proves nothing against forgery there.

**Lineage:** LIB-1's batch gate (G0) is still the promoted improver; PGATE-1 and PGATE-2 were both rejected ([registry](https://github.com/cainstudio/cain43-rsi-improver-001/blob/la-pgate1-90ab58/evidence_verifier/IMPROVER_LINEAGE.json)). No improved improver exists yet, so the recursive step has not been reached. Shared root cause: an always-on library taxes every task; the next candidate (not yet preregistered) makes library use task-conditional.

A separate real-task study, HF-1 (improvers choosing G1 search policies on the EVB-1 bank, held-out test on EVB-R tasks generated after preregistration) completed as a negative result: **REJECTED** (arms equivalent, Δ ≈ -0.0002, 95% CI [-0.0015,+0.0007]; all promotions regressive; dev screening misranked vs unseen EVB-R, brute force +0.108 over G1). See evb1 `HF1_REPORT.md` (commit `e293aaf`, prereg `30d1a0b`). No G2 qualification.

What these studies establish: **IMPROVER IMPROVEMENT: NOT ESTABLISHED. RECURSIVE IMPROVEMENT: NOT ESTABLISHED. TRANSFER: NOT ESTABLISHED (LIB-1's negative transfer replicates). INDEPENDENT REPLICATION: 0. BOUNDED RSI: NOT ESTABLISHED.**

## Latest update (2026-12-20)

- **PGATE-2 (confirmatory, 64/64 worlds, drand 6744742):** verifier PASS + tamper ALL DETECTED (10/10) with 4/4 byte-identical reruns. Decision: **REJECT** (MDL fails structural/unseen NI; SCHED fails matched-compute + structural/unseen NI). No promotion. LIB-1 remains G0. Evidence: `cainstudio/cain43-rsi-improver-001` `la-pgate1-90ab58` (PGATE-2 commits/reports).
- **HF-1 (real-task, evb1 `e293aaf`):** **REJECTED**. Dev screening misranked vs unseen EVB-R; all promotions regressive; brute force +0.108 over G1 on EVB-R. No G2.
- **Phase 1–4 local-verified evidence bundle (published branch):** [evidence/rsix-phase1-4-2026-12-20](https://github.com/cainstudio/cain-42-rsi-x/tree/evidence/rsix-phase1-4-2026-12-20/evidence/rsix_phase1_4) (gate v2 19/19, improver v1 10/10, improver v2 15/15, manifests ok; dev-only, not RSI proof).
- **HF-2:** draft/audited/freeze-scaffold only (local). NOT FROZEN / NOT EXECUTED / NOT PUBLISHED as confirmatory result.

Status unchanged: AGI NOT ESTABLISHED · RSI EXPERIMENTAL · BOUNDED RSI NOT ESTABLISHED · RECURSIVE IMPROVEMENT NOT ESTABLISHED · INDEPENDENT REPLICATION 0.

## Read this first

- [RSI_EVIDENCE_BRIEF.md](RSI_EVIDENCE_BRIEF.md) — **investor/technical evidence brief (honest status, raw links, what is NOT proven)**
- [EXTERNAL_REPLICATION_PACKAGE.md](EXTERNAL_REPLICATION_PACKAGE.md) — **external replication package (EXTERNAL_REPLICATION_PENDING, 0 verified)**

- [CURRENT_STATUS.md](CURRENT_STATUS.md) — plain-language current status
- [EVIDENCE_INDEX.md](EVIDENCE_INDEX.md) — direct links to every major claim/artifact
- [ACCEPTANCE_MATRIX.md](ACCEPTANCE_MATRIX.md) — claim-by-claim status gates
- [REPRODUCIBILITY.md](REPRODUCIBILITY.md) — how to verify/reproduce locally
- [LIMITATIONS.md](LIMITATIONS.md) — what this does *not* show
- [TIMELINE.md](TIMELINE.md) — G0–G10 and campaign timeline
- [RESEARCH_OVERVIEW.md](RESEARCH_OVERVIEW.md) — architecture and experiment map
- [status.json](status.json) — machine-readable status

## What is in this repo

- `improver/` — candidate generation, invention engine, adaptive selection, self-modification, evaluation.
- `generations/G0..G10/` — immutable generation snapshots (config/mechanism/policy/candidates/evals/lineage/invented).
- `inventions/` — provenance + candidate/validated synthesized mechanism programs.
- `experiments/` — preregistrations, equal-compute controls, second-order, compounding, inheritance, transfer, PS1 objective repair, campaign 2.
- `results/` — statistics, ablations, failures, plateau diagnosis.
- `verification/` — offline verifier, tamper tests, SHA-256 manifest.
- `reports/` — human-readable reports.

## Reproduce / verify locally

```bash
python3 verification/offline_verifier.py --root .
python3 verification/tamper_tests/tamper_test.py --root .
```

(Full rerun commands are in [REPRODUCIBILITY.md](REPRODUCIBILITY.md). `run_campaign2.py` mutates campaign artifacts and should not be rerun for publication verification.)

## Non-negotiable status

- **AGI: NOT ESTABLISHED.**
- **RSI: EXPERIMENTAL.**
- **FULL RSI: NOT ESTABLISHED.**
- Publication of evidence is not independent replication.
- Local verifier/tamper PASS is not proof of full RSI.
- A solver improvement is not proof of second-order RSI.
- A generation number is not proof of compounding.

---

## CAIN-42 unified research index (cross-project)

This repository is part of the CAIN-42 research portfolio (AGI: NOT ESTABLISHED / RSI: EXPERIMENTAL):

- Unified index (HEARTFORGE): https://github.com/cainstudio/cain-42-heartforge/blob/main/CAIN42_RESEARCH_INDEX.md
- HEARTFORGE / CRYPTON research: https://github.com/cainstudio/cain-42-heartforge
- CRYPTON entry point (integration branch/PR): https://github.com/cainstudio/cain-42-heartforge/blob/research/integration-viii-evolution/CRYPTON/README.md
- LSD (related): https://github.com/cainstudio/cain42-lsd-large-scale-discovery

Status vocabulary: PASS / PARTIAL / FAILED / NULL / NOT TESTED / NOT ESTABLISHED. No claim inflation.
