# research/b731b1: audit and second-order research on the RSI-X harness (session b731b1, CAIN-42 LA node)

Nothing outside `research/b731b1/` is modified on this branch. The harness and its G0–G10 evidence are untouched.

- `dev/reexec_G0_G5/`: re-execution of `run_rsix.py run` from `experiments/baseline_snapshot/code` (copied unmodified) in a scratch directory.
  - Exit code 1: it crashed while writing invention provenance, after G0–G5.
  - The mechanism lineage reproduced; the policy lineage diverged at G3 (G5 policy `pol_91ff9b2a`, published `pol_3f247f3d`).
- `dev/metanoise/`: development measurements of meta-evaluation noise and of in-sample vs validated discovery yield. `metanoise.py` and `metanoise2.py` expect `G0.json`, `G5.json` and `G9.json` (copies of `generations/G*/config.json`) in the working directory.
- `so2/`: preregistered confirmatory study SO2 (code, preregistration, then raw results and analysis).
