# Claim Registry

| Claim | Status | Evidence |
|---|---|---|
| RSI-X software loop operationally closed (code path) | IMPLEMENTED / LOCALLY VERIFIED | code + verifier/tamper pass |
| Candidate program execution uses sandbox + worker + bwrap when available | IMPLEMENTED / LOCALLY VERIFIED | evaluator/worker/sandbox code; smoke tests |
| Offline verifier detects semantic tamper after checksum regen (tested cases) | TESTED LOCALLY | tamper test T4/T5 |
| Existing 5 tamper cases detected | TESTED LOCALLY | tamper test T1-T3 |
| External cryptographic anchor | NOT ESTABLISHED | no signing identity/attestation |
| GitHub publication of this exact hardened working copy | NOT PERFORMED | no git push from this dir |
| Grokbot Scan 10 (external AI audit, 2026-12-24) | CERTIFIED for C1 reproducibility + C2 evidence/release integrity (scope-limited; audited commits only; main@e49e58d) | see `evidence/GROKBOT_SCAN_10_ATTESTATION.md` |
| Independent external security audit of this branch | NOT PERFORMED | this branch not covered by Scan 10 |
| Scientific RSI | NOT ESTABLISHED | scope limitation |
| AGI / Level E | NOT ESTABLISHED | scope limitation |
| Independent external scientific replications | 0 | none |
