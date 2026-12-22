# Stage 18 baseline (recorded before any Stage 18 change)

REVIEW PROPOSAL — NOT FROZEN — NOT AUTHORIZED

AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED · SECOND-ORDER RSI: NOT SUPPORTED · INDEPENDENT EXTERNAL REPLICATION: NOT ESTABLISHED

Recorded 2026-12-22T05:04:52Z from fresh anonymous clones (empty HOME, no credentials, no git configuration). Machine-readable copy with file hashes: `STAGE18_BASELINE_RECORD.json`. The console log and every verifier output are in this folder, unedited.

## Where everything was

| Ref | Commit |
|---|---|
| cain-42-rsi-x `main` | `6c00de557f206787a53f19e5f1a2b93b2561dc18` |
| Stage 17 branch (Stage 18 starts here) | `dd2822cd455eafd53d36bf2e22943068df656682` |
| Stage 17 diagnosis branch | `a0145271c26318c486c5df22d707f71079736571` |
| Stage 16 / 15 rev5 / rev4 / rev3 / 14 / 13 | `a7e0d06` / `e96baed` / `884c80c` / `111107e` / `171aca5` / `3f626d5` |
| HDA repository `main` | `192fc506d4a0fec1683c39421deb9b3e8ba7d16a` |
| Mission repository `main` / release tag | `a36493c` / `ad6bbeb` |

## Verifier results before changes

| Verifier | Result |
|---|---|
| verify17 `--remote` | 44/44 |
| Stage 17 negative controls | all rejected |
| rev5 verifier `--remote` | **39/40**: only "remote: main unchanged (7a138be)" fails; this stale pin is known and diagnosed since Stage 16 and is not fixed retroactively |
| verify16 `--remote` | 43/43 |
| Diagnosis tests / real-state check | 13/13 / PASS (MAIN_DOCS_ONLY_UPDATE) |
| main `verification/offline_verifier.py` | 65 checks, 0 errors |
| Audit kit `--all --fetch --network` | 78 verified, 0 failed, 5 flagged, 0 unavailable; 15/15 negative controls; 26.1 s |

## Open flags entering Stage 18

F1 RSI-SO-1 verdict label not derivable from its preregistration · F2 HDA `reproduce.sh` unusable by outsiders · F3 HDA README "external verification" unverifiable · F4 stale Stage 13 freeze-manifest entry · F5 ten claims integrity-only (L1).
