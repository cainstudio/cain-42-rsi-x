# Reproduce and check Stage 19

Needs Linux on x86-64, gcc, Python 3.12 or newer. `scipy` and `numpy` only for the reference checks, `py_ecc` only for the beacon's BLS check. Run everything from `experiments/stage_19`.

**Check integrity (seconds)**

    python3 manifest19.py verify

**Recompute every verdict from the raw rows (about a minute)**

    gunzip -k results/final/rows.jsonl.gz
    python3 analysis19.py results/final/rows.jsonl /tmp/RESULTS.json
    python3 independent/recalc19.py results/final/rows.jsonl results/RESULTS.json 20 0/1 /tmp/recalc_0.json
    python3 closure19.py results/RESULTS.json statistics_audit/results/QUALIFICATION_MATRIX.json results/CHECKS.json /tmp/CLOSURE

**Second verifier, written separately:** commands in `independent/second_validation/README.md`.

**Re-run part of the experiment.** Everything is deterministic: same seeds, same bits.

    python3 reproduce19.py train 0 results/train/train_rep0.jsonl      # one training replicate from scratch
    python3 reproduce19.py final T1_near-0 T5_far-1                    # these held-out families, all arms

**Repeat the statistical qualification**

    python3 statistics_audit/run_all.py /tmp/stats_qualification 4

A repeat of the published campaign is reproduction by re-execution. It is not external replication; that needs an unrelated party, ideally with their own implementation of the search.
