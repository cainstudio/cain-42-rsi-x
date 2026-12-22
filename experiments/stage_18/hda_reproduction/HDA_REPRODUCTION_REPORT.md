# F2: HDA reproducibility — what an outsider can do today

REVIEW PROPOSAL — NOT FROZEN — NOT AUTHORIZED

AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED · SECOND-ORDER RSI: NOT SUPPORTED · INDEPENDENT EXTERNAL REPLICATION: NOT ESTABLISHED

**Independence: none.** Everything below re-executes or re-checks CAIN-42's own published code. It was run by the authoring AI system. It shows the published numbers follow from the published code and frozen inputs. It is **not** an independent reproduction (L3) or replication (L4).

## 1. Offline integrity: VERIFY.py (the HDA repository's own verifier)

The verifier ran unmodified from two fresh anonymous clones in different directories, with network blocked and HOME empty: `python3 -I -B VERIFY.py`.

- Result: **5/5 PASS in both runs**, exit 0, identical output, about 0.2 s each.
- The clones were unchanged afterwards.
- Record: `VERIFY_PY_TWO_CLONES.json`.

## 2. Frozen-seed replay of RSI-SO-1: `replay_rsi_so1.py`

Running `second_order_rsi.py` as published would **not** reproduce anything. It would:
- fetch a new drand beacon;
- draw new seeds;
- overwrite the frozen preregistration;
- contact two RFC-3161 timestamp services;
- run a new confirmatory experiment.

The replay does none of that. Instead it:
1. extracts the pinned commit into an empty directory;
2. applies a two-part portability patch to that copy only (`PORTABILITY_PATCH.diff`):
   - the hard-coded `/root/cain-studio-platform` becomes the copy's own root, in 9 files;
   - a `cain/hda2_rsi` import shim is added;
3. calls `run_rsi_arm_for_seed` for all 8 arms × 20 frozen seeds, in a child process with `-I`, empty HOME and proxies pointing at a closed port;
4. compares every row with the published `raw_rows`, excluding only wall-clock fields.

| Run | Clone | Rows identical | Runtime (4 workers) | Peak RSS |
|---|---|---|---|---|
| smoke | clone 1 | 4/4 | 3.0 s | 29 MB |
| A | clone 1 | **160/160** | 78.2 s | 30 MB (parent) |
| B | clone 2 (other directory) | **160/160** | 78.4 s | 30 MB (parent) |

Records: `replay_run_A.json`, `replay_run_B.json`, `replay_smoke_4_jobs.json`. They hold every code hash, the patch hashes and the prereg hash (`638b84a8…`, equal to the one cited in the results).

The two reproduced-row files have different SHA-256s even though every row matches. The cause is wall-clock timing fields and pool completion order; the comparison is per row, keyed by (arm, seed).

## 3. The HDA-1 frozen record

- The verifier `reproduce.sh` calls `cain/hda/verify_hda1_offline.py`. It is not in the HDA repository; it is at `code/hda/verify_hda1_offline.py` in the public `cainstudio/cain-42-rsi-mission-2026-12-12`.
- The 600 HDA-1 raw rows are in that repository too.
- Stage 18 recalculated the HDA-1 result from those rows independently (kit check C21: seeds re-derived, statistics match, rule passes on both salts).

## 4. Environment

Ubuntu 26.04.1 (Linux 7.0), Python 3.14.4, git 2.53.0, Intel Xeon (Skylake), 6 vCPU, 15.8 GB RAM.

## 5. Handoff (not applied)

`PROPOSED_HDA_PATCH/` contains `REPRODUCE_PORTABLE.sh` and `ERRATA_REPRODUCTION.md`. It only adds files: the hash-locked `reproduce.sh` stays unchanged. Applying it needs the HDA repository owner's written authorization.
