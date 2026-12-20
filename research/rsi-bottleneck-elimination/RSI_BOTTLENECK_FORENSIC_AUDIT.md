# RSI Bottleneck Forensic Audit (2026-12-20)

## Scope
Grounded in local-verified artifacts and public repo state inspected this session. No claims invented.

## Evidence lineage (key points)
- **G0–G10 RSI-X lineage** exists in repo (generations/, results/, verification/). Public status remains experimental; independent replication 0.
- **LIB-1 (G0 improver baseline, la-lib1-90ab58, d5005f4):** INHERITANCE_SPECIFIC_BUT_COMPUTE_EXPLAINED. Matched-compute not supported (-0.020). Negative transfer (unseen -0.200, structural -0.061). Verifier PASS, tamper 6/6.
- **PGATE-1 (758e3d4):** COSTGATE_REMOVES_HARM_BUT_COMPUTE_EXPLAINED. Worse than matched compute (-0.239, 0/32 wins). Outer gate REJECT.
- **PGATE-2 (3747373, 64/64 worlds, drand 6744742):** HARMFUL_OR_COMPUTE_EXPLAINED. MDL: motif gain +0.0875 (p=0.0004) but fails structural NI (-0.0469, LCB -0.0617) and unseen NI (-0.1703) => REJECT. SCHED: fails matched compute (-0.057) and transfer => REJECT. Verifier PASS + tamper 10/10, 4/4 reruns byte-identical.
- **HF-1 (evb1 e293aaf, prereg 30d1a0b):** REJECTED. Arms equivalent (Δ≈-0.0002, CI [-0.0015,+0.0007]). All promotions regressive. Dev screening misranked vs unseen EVB-R (brute +0.108 over G1). No G2.
- **Phase 1–4 local evidence bundle:** published on branch `evidence/rsix-phase1-4-2026-12-20` (gate v2 19/19, improver v1 10/10, improver v2 15/15, manifests ok). Dev-only.
- **HF-2:** draft/audited/freeze scaffold only (local). NOT FROZEN/EXECUTED/PUBLISHED.

## Bottlenecks (highest impact)
1. **Transfer/generalization failure (primary):** candidates gain on familiar slices but regress/fail on unseen/structural/OOD tasks (LIB-1, PGATE-2 MDL, HF-1).
2. **Evidence-selection miscalibration:** HF-1 dev distribution misranked policies vs deployment/unseen distribution; promotions harmful.
3. **Improver-overhead / compute accounting:** library/gate mechanisms can consume budget without net matched-compute benefit (PGATE-1/2).
4. **No promoted improver generation:** LIB-1 remains G0; no G1/G2 improver passed frozen gate.
5. **Independent replication = 0; CRYPTON/provenance partial.**

## Reusable infrastructure
- Offline verifiers/tamper tests (RSI-X, pgate2 verify.py, evidence_verifier).
- Preregistered drand-seeded confirmatory pattern.
- Promotion gate v2 (fail-closed) and gate improver v1/v2.
- HF-1 harness/results/manifests (immutable baseline).

## Not to duplicate
- LIB-1/PGATE-1/PGATE-2/HF-1 completed experiments.
- Existing phase1-4 evidence bundle.

## Next highest-value experiment (scientifically justified)
HF-2 mixed-distribution screening (disjoint dev-generated + EVB-1 dev/probe; confirmatory EVB-R-confirm only after freeze) with harmful-promotion/false-reject metrics, matched ops budget, ablations, and frozen prereg. Only after freeze+power justification.
