# Stage 20.24 governance checkpoint: PRESERVED, NOT INTEGRATED

Commit `d021ae5093d4d2aaa34885798abf5e8d5661ae46` was developed next to the published branch and never merged into it. It is kept here so that the work can be read, rerun and, later, reconciled. It was never merged. Since Stage 20.31, parts of it are used after a [decision for each file](../STAGE20_31_CHECKPOINT_RECONCILIATION.md).

| Item | Value |
|---|---|
| Shared base with the published branch | `4bdea264adc3bfad0a2e7b965a0b6d9e672cc1a1` |
| Commits after the base | 14 on the checkpoint side, 4 on the published side (to `304c6e0`) |
| Bundle | [`rsix-stage20-24-governance.bundle`](rsix-stage20-24-governance.bundle), an unchanged copy |
| Bundle SHA-256 | `e6f7f69eee318a74f8f86cb71fdd443f56c248836aa7eb1f3a9a718d00c43d83` |
| Reviewable source changes | [`checkpoint.patch`](checkpoint.patch): applied to the base, it gives exactly the checkpoint's tree |

## Get it

```bash
git clone https://github.com/cainstudio/cain-42-rsi-x && cd cain-42-rsi-x
git checkout stage20.27-verified-evidence-release
B=evidence/rsix/stage20/stage20.24-checkpoint/rsix-stage20-24-governance.bundle
git bundle verify "$B"
git fetch "$B" stage20.24-governance-checkpoint:refs/heads/review/stage20.24
git log --oneline 4bdea264adc3bfad0a2e7b965a0b6d9e672cc1a1..review/stage20.24
```

## What it changes

- One launcher (`improver/invention_engine/launch.py`) for every program execution, with no weaker fallback.
- Worker isolation measured from inside the worker (`isolation.py`): namespaces, identity, mounts, limits, seccomp.
- Candidate source is checked without running it in the calling process.
- Version 2 receipts and a verifier that needs expectations held by the reviewer.
- Campaign promotion that needs separate verification and authorization callbacks.

Six files also changed on the published branch with real conflicts or overlaps, and need a three-way reconciliation: `improver/evaluation_engine/evaluator.py`, `improver/evaluation_engine/security_profile.py`, `verification/receipt_verifier.py`, `evidence/claim_registry.json`, `evidence/investor_evidence_manifest.json`, `verification/SHA256SUMS.txt`. `run_rsix.py` conflicts as well.

## Raw results

| Folder | What it is | Provenance |
|---|---|---|
| `raw/live-d021ae5/` | 33/33 targeted cases, real worker | names commit `d021ae5` inside |
| `raw/live-5d7e9ad/` | 33/33 targeted cases, an earlier checkpoint commit | names commit `5d7e9ad` inside |
| `raw/offline/` | 20/20 receipt cases, no worker | the commit that ran it is **not recorded**; two runs were byte-identical, one copy is published |
| `raw/clean-clone-rerun-d021ae5/` | 33/33, rerun for this release from a clone built only from GitHub and the bundle | this release |

The authorizer in all of these runs is a fixture that approves requests. They show worker isolation and receipt checks, not independent approval, and no production adoption was run. All runs were on one Linux host.
