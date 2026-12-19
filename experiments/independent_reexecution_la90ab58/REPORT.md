# Independent re-execution by a second session (LA node, Claude Code session 90ab58)

This session did not author RSI-X G0–G10 or C3. It re-ran them on the same host, so this is a **non-author internal re-execution**, NOT an independent external replication (that count stays **0**).

## 1. C3a / C3b pilots: re-execute identically
The scripts were run from the published commit `c2e9b15` with the argv recorded in each JSON's `meta`. Rows and aggregates are identical. See [c3_rerun/COMPARISON.txt](c3_rerun/COMPARISON.txt).

## 2. G0–G5 from `experiments/baseline_snapshot/code`: does NOT reproduce the snapshot's results
- Command: `python3 run_rsix.py run --out .` on a copy of `baseline_snapshot/code`. The `inventions/candidates` and `inventions/validated` directories had to be created first, because the script crashes without them.
- Result: [COMPARISON.txt](g0g5_snapshot_rerun/COMPARISON.txt). Of 88 JSON artifacts, **45 are identical and 43 differ**.
  - **Reproduced:** the sealed solver scores (G0 0.4584, G1–G5 0.5648), the equal-compute random control, transfer and compounding.
  - **Not reproduced:** the policy lineage (G3 adopts `pol_53a5b217` instead of `pol_d0686a66`; G5 policy `pol_91ff9b2a` instead of `pol_3f247f3d`), the invention count (12 vs 11), and the G0-vs-G5 second-order test.
- **Cause, from file times ([SNAPSHOT_FILE_TIMES_UTC.txt](g0g5_snapshot_rerun/SNAPSHOT_FILE_TIMES_UTC.txt)):**
  - The G0–G5 results were written at 23:26:53.
  - `generator.py`, `self_modify.py`, `invent.py`, `run_rsix.py` and `evaluator.py` were then edited between 23:28 and 23:31. Among other things, this added the `compose_hybrid` operator.
  - The "baseline snapshot" code was copied at 23:30:42, after those edits.
  - So **the code that produced G0–G5 was not preserved**. The snapshot holds campaign-2 code, and the snapshot's G0 config has no `compose_hybrid`.
- **Second-order test on re-execution:** G5 − G0 policy yield = +0.0425, 95% CI [+0.004, +0.081], p = 0.017 (10 meta-episodes, 1 lineage). The original was +0.0098, CI [−0.031, +0.050], p = 0.314.
  - This is **not evidence of second-order RSI**. It is post hoc, uses modified code and a single lineage, and was not preregistered.
  - What it shows is that the conclusion **flips with small code changes**, i.e. it is fragile.
  - The preregistered-style 30-episode campaign-2 test remains the reference: +0.00525, CI [−0.021, +0.031], inconclusive.

## Consequence for status
- Generational inheritance is **PARTIAL**. Sealed scores re-execute, but the G2–G5 policy lineage cannot be re-executed from the preserved code.
- Nothing is upgraded.
