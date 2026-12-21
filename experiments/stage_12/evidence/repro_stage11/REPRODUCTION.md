# Stage 11 reproduction from a clean clone (Stage 12, step 1)

- Anonymous clone of `campaign-governed-rsi-stage11-2026-12-21`; checked out the frozen commit `8638daf`; clean tree.
- Ran `python3 -I run11.py prereg/PREREGISTRATION.json /srv/cain42-stage12/repro_s11`. The run took 15:38–15:56Z; it finished with rc 0.
- **All 368 lineage checkpoints (`G*.json`, `FINAL.json`) are byte-identical to the published run** (`fb75a2d:experiments/stage_11/evidence/main_8638daf`).
- `RESULTS.json` is identical except for the `meta` timing fields (start, end, phase seconds).
- The independent verifier (`verify11.py`) on the reproduction: PASS, 11/11 (`VERIFY11_repro.json`).
