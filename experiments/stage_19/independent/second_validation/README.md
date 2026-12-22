# Second validation of Stage 19 (separate Claude session)

Written by another session of the same AI model, for the same user. This is internal checking. It is NOT independent external replication.

| File | What it does | Independence |
|---|---|---|
| `scorer.c`, `score_rows.py` | re-score programs from raw rows | blind: written from SPEC.md only; rsi19.c and indep19.py not read |
| `blind_vs_engine.py` | compares that scorer with the engine as a black box | imports the engine only as the object under test |
| `validate_stats.py` | derives and stress-tests the crossed-cluster test (needs numpy, scipy) | separately written, NOT blind: stats19.py was read first |
| `verify_campaign.py` | ledgers, lineage, SELF/FROZEN symmetry, all contrasts, Holm, verdicts, G0 first-order gain, motif provenance, compute | stdlib, no campaign imports; NOT blind |
| `verify_beacon.py` | held-out key: beacon, timing, derivation (BLS signature not checked) | separately written, NOT blind |
| `power.py` | replicate count from pilot variance (needs numpy, scipy) | separately written, NOT blind |
| `selftest.py` | verifier on synthetic data, with 8 tamper cases | synthetic data only |

    gcc -O2 -ffp-contract=off -o scorer scorer.c -lm
    python3 score_rows.py ROWS.jsonl OUT.json all 4
    python3 -I verify_campaign.py PREREG.json ROWS.jsonl TRAIN_LEDGERS... --results RESULTS.json --ledger final_ledger.jsonl --out OUT.json

Known limits: the search itself is not re-implemented, so it can only be reproduced by re-running the engine. `runs` and `ops` are the engine's own counts.
`results/` keeps every run, including `validate_stats_run1`, which had a rounding bug fixed in run 2.
