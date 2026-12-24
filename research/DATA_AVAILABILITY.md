# Scientist access: historical RSI-X

These are pointers into existing public Git objects, not new observations, reconstructed raw data or scientific approval. [Dataset catalog](DATASET_CATALOG.json) records exactly what is indexed.

| Evidence | Access and limitation |
|---|---|
| G1 per-candidate historical experiment rows | Public `generations/G1/candidates.json` at `4424ccff351a626d94015f2b65549ab60526c985`; all 24 recorded choices, including rejected candidates, without filtering. Scores are development means, not raw solver pulls or independent task observations. |
| G1 evaluation aggregate | Public `generations/G1/evaluation.json` at the same commit; sealed+parent summaries, not independently rescorable raw observations. |
| Historical preregistration | Public `experiments/preregistrations/preregistration.json` for the older G0–G5 run, not the frozen Stage 20.2 registry. Inspect its salt, seeds and fixed budgets alongside the generation artifacts. |
| Stage 20.2 original archives, receipts and interrupted tails | Not in the public Stage 20.11 projection. Custody verification was performed locally; a public reader cannot recompute the raw evidence claims. The three interrupted records are class C, not replacement-ready. |
| Stage 20.12 prospective design | Local design and simulated calibration only. No confirmatory task instances, pilot observations or new experimental records exist in that study. |

Use the public review ref in [claim registry instructions](../verification/evidence_registry/CLAIM_REGISTRY.md), check the immutable commit, then obtain `git show <commit>:<artifact_path> | sha256sum` for each catalog entry. Run `python3 -IB verification/verify_lineage.py --root .` from the audit checkout to cross-check historical G0–G10 artifact relationships. This is not a fresh score replay. No scientific qualification, meta-improvement, Level E, AGI or independent replication is established.
