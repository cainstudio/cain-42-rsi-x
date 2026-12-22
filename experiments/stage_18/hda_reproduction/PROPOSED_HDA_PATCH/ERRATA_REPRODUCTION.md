# Errata: reproduction instructions (PROPOSED — not applied)

AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED · SECOND-ORDER RSI: NOT SUPPORTED · INDEPENDENT EXTERNAL REPLICATION: NOT ESTABLISHED

Proposed by CAIN-42 Stage 18 for `cainstudio/cain42-hda1-stream-v2-rsi-evidence`. **It has not been applied.** Applying it needs the repository owner's written authorization.

`CAIN_REPRODUCTION_PACKAGE/reproduce.sh` is listed in the package's `SHA256SUMS.txt`, so it is **left unchanged** (editing it would break the frozen manifest). Its problems:

| Line | Problem | Where the thing actually is |
|---|---|---|
| `REPO="${1:-/root/cain-studio-platform}"` | default is a folder on CAIN's own server | the clone root; `VERIFY.py` passes it explicitly |
| `cain/hda/verify_hda1_offline.py` | not in this repository | `code/hda/verify_hda1_offline.py` in `cainstudio/cain-42-rsi-mission-2026-12-12` |
| `cain/hda2_rsi/*.py` (5 scripts) | not in this repository | `src/cain_hda2_rsi/*.py`; each also hard-codes `REPO = pathlib.Path("/root/cain-studio-platform")` and imports `cain.hda2_rsi` |
| `python3 cain/hda2_rsi/second_order_rsi.py` | as published this **starts a new study**: new drand beacon, new seeds, overwrites the frozen preregistration, contacts timestamp.sectigo.com and timestamp.digicert.com | replay on frozen seeds: `tools/replay_rsi_so1.py` (proposed) |

Proposed additions (no existing file changes):
- `REPRODUCE_PORTABLE.sh`: offline verification; optional frozen-seed replay.
- `tools/replay_rsi_so1.py`: a copy of CAIN-42 Stage 18 `experiments/stage_18/hda_reproduction/replay_rsi_so1.py`.
- This errata file, linked from README.md.

Stage 18 result (cain-42-rsi-x branch `campaign-governed-rsi-stage18-independent-reproducibility-2026-12-22`): from two fresh anonymous clones, the replay regenerated **all 160 published RSI-SO-1 rows identically** (wall-clock fields excluded), about 78 s each on 4 cores. This shows that the published rows follow from the published code and frozen seeds. It is **not** an independent reproduction: the same organisation's code, re-run by the authoring AI system.
