# Stage 20.16 — measured baseline and integration inventory

[Machines and results](BASELINE_INVENTORY.json). The engineering work started at `d93db99d676e638c3cf2faa4f50a5f322fab3701`; the separate local prospective-design commit was `6da50ae2c3a75a84222683d6d57d6bb1bc3bd964`. Neither the claimed 115/116 checks nor five tamper cases appeared in the audited checkout. A clean extraction actually returned 65 checks, one checksum check failure covering five paths, and no executed legacy tamper cases because its three-case runner refused to proceed from a failed baseline. No historical hash was regenerated.

| Plane | Source / present evidence | Remaining distinction |
|---|---|---|
| Invention and evaluation | `improver/invention_engine/invent.py`, `improver/evaluation_engine/evaluator.py`, `run_rsix.py`, `run_campaign*.py` | Current root invention and evaluator are distinct from archives under `experiments/`; do not infer experimental coverage from fixture execution. |
| Selection and policy | `improver/adaptive_selection/selector.py`, `improver/candidate_generation/generator.py`, `improver/self_modification/self_modify.py`, `run_campaign3.py` | Historical inheritance is not a trusted persisted-state format. |
| Governance and authority | `experiments/governed_rsi_42/stage_10_14/src/`, `experiments/stage_20/governor20.py`, `experiments/stage_20/isolated.sh` | Integration evidence in the repo is not a verified live CAIN/MCPGate deployment or independently trusted signature. |
| Verification/preservation | `verification/offline_verifier.py`, `verification/tamper_tests/tamper_test.py`, historical manifests and Stage 20.11 review | Historical snapshots and hashes do not independently prove ClawX retention, trusted time or external approval. |
| Portal | `cainstudio/CAIN-42-INVESTOR-AND-TECHNOLOGY-OVERVIEW`, commit in JSON | Source identified via GitHub owner/repo metadata, not changed; `make_evidence.py` is not connected to the RSI-X feed. Production sync is not verified. |

Original Stage 20 remains incomplete. No experimental searches, candidates, observations, production adoption, or external audit were launched for these changes. Only benign engineering fixtures were run.
