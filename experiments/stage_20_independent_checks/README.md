# Stage 20: independent internal checks

By the third Claude session on this project, 2026-12-22. **Internal evidence:** same AI model family, same owner, same machine as the campaign. This is not external replication.

**Stage 20 is not frozen and has no held-out result.** Nothing here shows that the RSI-X loop works. AGI: NOT ESTABLISHED. RSI: EXPERIMENTAL. Full RSI-X loop, second-order RSI and external replication: NOT ESTABLISHED.

| Folder | What it is | Result |
|---|---|---|
| `blind_verdict/` | Statistics and verdict program written from the protocol text without reading the campaign's verdict code. The author had seen pilot development gains: code-blind, not outcome-blind (`STATUS.md`) | Self-tests 14/14. On synthetic campaigns it agrees with the campaign programs; the campaign session counted 1,077 numbers with 0 differences on its 3 cases, the review session 0 verdict differences on 5 |
| `blind_verdict/AMBIGUITIES.md` | Places where the protocol did not decide a verdict | Settled in the protocol text by the campaign session, by its account always in the stricter direction |
| `sandbox_escape/` | Raw proof that `isolated.sh` of commit 7adad7c could be escaped, and the same probe on the replacement | Before: a program inside started an unrestricted root service. After: blocked |
| `governor_attacks/` | Attacks on the signed-receipt governor, three rounds | fbdf1ac: 9 blocked, **4 not blocked**. 3607646: 15 blocked, **2 not blocked**. 59365a3: 16 blocked, **1 not blocked** |
| `engine_service_trial/` | Trial of an engine that computes only with a receipt; **not used by Stage 20** | 15 of 15 checks as expected; not integrated |
| `receipt_service_attacks/` | Attacks on a separate receipt service that is not part of Stage 20 | 46 blocked, **2 not blocked, plus one shared-memory hole** |
| `search_second_implementation/` | Start of a second implementation of the search: bandit scoring only, written from SPEC.md | **Incomplete**, not compared with the engine; the search needs a written specification first |

The governance attacks and the findings are on the campaign branch, `experiments/stage_20/engineering/results/governance/third_session/`.

## Limits
* `verdict3b.py` follows the protocol texts in `text2/`. The protocol has changed since: a later generation must now also reach the smallest effect. The program reports both readings and must be updated and rerun on the frozen text.
* The synthetic input rows (about 17 MB per case) are not included. The generator of the three campaign cases is `statistics_audit/synthetic_rows.py` on the campaign branch.
* `sim.c` still contains a switch for two readings of the fading-reward task. The protocol now settles it: the score uses the unchanged base quality (switch 0).
* Sensitive host paths in the probe files are replaced by PRIVATE_PATH_n (numbered separately from the campaign branch). Nothing else in them was changed.
* The first self-test of the first program gave 12/13 because of a mistake in the test. The first run on shared rows crashed on an undocumented row format. Both are described in `STATUS.md`.

Check the files: `cd experiments/stage_20_independent_checks && sha256sum -c SHA256SUMS`
