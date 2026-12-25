# Readiness for Stage 20.36.3

Stage 20.36.2 · baseline `e49e58dd679c0f1297c8a4c00f3d167e4bae0f54` · implementation `f59667d18ef52b843b17d60951a1cfb74e225eb1` · 2026-12-25

**Not ready to be called closed.** Open points, most important first:

| Open point | What closes it | Who decides |
|---|---|---|
| 24 frozen files without a check | keep the frozen copies as one archive with its hash, unpacked only by the replay. This changes where frozen evidence lies, not its bytes | owner |
| No approver, no witness, no second machine | see the document on separate machines | owner |
| Stage 20.33 programs not covered | bring the same check to that branch | owner, before any merge |
| No outside review | someone who did not write this tries to break it | owner |

No campaign should start before the first two are done. None can: the trust file is empty.

AGI NOT ESTABLISHED. RSI EXPERIMENTAL. LEVEL E NOT ESTABLISHED. FULL RSI-X LOOP NOT ESTABLISHED. INDEPENDENT EXTERNAL REPLICATIONS: 0.
