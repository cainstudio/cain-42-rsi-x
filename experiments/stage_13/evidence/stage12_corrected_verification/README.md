# Corrected verification of Stage 12 (new artifact; the historical result is unchanged)

**Original result, preserved:** `experiments/stage_12/evidence/main_0a04043/VERIFY12.json` is 14/15, with a FAIL on
`run tree clean (frozen code): git_dirty=True`. That file is not modified, and the failure stays on record.

**Why it failed.** `run12.py` created its output folder `evidence/main_0a04043/` inside `experiments/stage_12/` and
only then ran `git status --porcelain .`, so the clean-tree check saw the run's own output. The flag is recorded in
`RESULTS.json` at run time and cannot be changed afterwards.

**Why it stays preserved.** The original verifier did what it was written to do. Editing its output, or re-running
it until it passed, would rewrite history.

**Corrected procedure** (`reverify12_corrected.sh`, run 2026-12-21 from a fresh anonymous clone of the public
repository at `9efed0e8d12cb24c92a90a7b8de5823f2b3c34a2`):

| Step | Result |
|---|---|
| Tree clean before any output is created (all output kept outside the clone) | true (0 porcelain lines) |
| Frozen commit `0a04043` is an ancestor of the results commit | true |
| Files of the frozen commit modified or deleted by the results commit | 0 (src/, run12.py and verifier/ tree hashes identical) |
| SHA-256 manifest | OK, 1,109 entries |
| Unmodified `verify12.py` on the fresh clone | the same 14/15; the only failure is the recorded `git_dirty` flag |
| Tree clean after the verifier ran | true |
| **Corrected verdict** | **PASS** |

**Limitation.** No procedure can prove after the fact that the working tree was clean at the moment `run12.py` started.
What the corrected procedure does prove is that the committed code, which the verifier re-scores against, is
byte-identical to the code frozen before the run.

**Fix going forward.** `run13.py` checks cleanliness, and refuses to run on a dirty tree, before it creates any output.
