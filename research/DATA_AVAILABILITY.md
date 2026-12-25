# Data Availability

## Available (in repo / published branch)
- Generation/evaluation/lineage/config artifacts under `generations/G0-G5/`
- Experiment summaries under `experiments/`
- Statistics and ablations under `results/`
- Verification outputs and tamper tests under `verification/`
- Claim registry and investor evidence manifest under `evidence/`
- Public audit package under `verification/public-audit/`

## Not available / not established
- Grokbot Scan 10 (2026-12-24) external AI audit: C1 reproducibility CERTIFIED, C2 evidence/release integrity CERTIFIED for audited scope (cain-42-rsi-x main@e49e58d...). Overall NOT CERTIFIED, C3 NOT CERTIFIED. This branch not covered. Signatures NOT VERIFIED BY CAIN.
- Independent external audit report for this branch: NOT PERFORMED.
- External cryptographic attestation/signature verification by CAIN: NOT ESTABLISHED (Scan 10 archive hashes published; archive not received/verified by CAIN as of 2026-12-24).
- Independent scientific replication dataset: NOT AVAILABLE (0 replications).
- Any withheld confidential engine source: NOT PUBLISHED (see WITHHELD_COMPONENTS.json).

## Integrity
- File hashes are bound in `verification/SHA256SUMS.txt` and evidence manifests.
- Claims must bind to repo+commit+artifact_path+SHA256+verification result+claim level.
