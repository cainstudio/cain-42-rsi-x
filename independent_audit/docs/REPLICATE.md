# How to verify and replicate CAIN-42, from seconds to months

**AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED · SECOND-ORDER RSI: NOT SUPPORTED · INDEPENDENT EXTERNAL REPLICATION: NOT ESTABLISHED**

Verification and replication are different things. Only the first step takes seconds.

| Step | Time | What you learn | Level |
|---|---|---|---|
| 1. Run the independent audit kit | **about 30 s** (plus an 11 MB download) | the evidence is intact; the published numbers follow from the raw data | L1, L2 |
| 2. Run CAIN-42's own published verifiers | minutes | the authors' checks pass on your machine (not independent: written by the same system) | none |
| 3. Rerun experiments with the public code | **hours** per experiment, on 6–8 cores (the authors' estimate; not measured by this kit) | whether the same code regenerates the same raw data | toward L4 |
| 4. Reimplement the method yourself | days to weeks | whether the result depends on CAIN-42's code | L3 |
| 5. Independent replication by another group | months | whether the finding holds at all | L5 |

**No claim has reached L3, L4 or L5.**

## Step 1: verify (about 30 seconds)

```bash
git clone --depth 1 -b campaign-governed-rsi-stage18-independent-reproducibility-2026-12-22 https://github.com/cainstudio/cain-42-rsi-x.git cain42-audit
sh cain42-audit/independent_audit/run_audit.sh        # or: python3 cain42-audit/independent_audit/independent_audit.py --all --fetch
```

Without installing anything, open the **independent-audit** badge on the main README: GitHub runs the same commands and shows the report. It runs in the project's own repository (convenience, not independence); fork the repository to run it under your own account.

## Step 2: the authors' own verifiers (not independent)

```bash
git clone https://github.com/cainstudio/cain-42-rsi-x.git && cd cain-42-rsi-x
git checkout campaign-governed-rsi-stage14-2026-12-21
python3 -I experiments/stage_14/verifier/verify14_diag.py . --reexec 6 --with-transfer --with-tests
```

## Step 3: rerun experiments (you execute CAIN-42 code: use a sandbox)

Run third-party code in a container or virtual machine with no credentials, and as a non-root user.

- **Stage 14** (commands published in `experiments/stage_14/STAGE_14_STATUS.md`; audit check C17 confirms the scripts exist):

  ```bash
  python3 -I experiments/stage_14/diagnostics/replay14_diag.py experiments/stage_13 experiments/stage_13/evidence/main_1fe732d OUT.jsonl --reps 0,1,2,3,4,5,6,7 --workers 6
  python3 -I experiments/stage_14/diagnostics/cf14_library.py experiments/stage_13 experiments/stage_13/evidence/main_1fe732d OUT --variants C_REPRO,C_SCR,C_EMPTY --reps 0-31 --workers 6
  ```

  Compare `OUT.jsonl` with `experiments/stage_14/data/`, then run the audit kit's calculations on your output.
- **HDA-1, Stream V2, RSI-SO-1** (repository `cain42-hda1-stream-v2-rsi-evidence`). **The published `CAIN_REPRODUCTION_PACKAGE/reproduce.sh` does not work as written** (audit finding C17):
  - it defaults to the authors' private path `/root/cain-studio-platform`;
  - it calls `cain/hda/verify_hda1_offline.py`, which is not in the repository;
  - it lists the rerun scripts under `cain/hda2_rsi/`, but they are published under `src/cain_hda2_rsi/` (`phase1_2_forensics.py`, `phase3_frontier.py`, `phase4_inventor_eval.py`, `phase5_stream_v2_eval.py`, `second_order_rsi.py`).

  Read each script's header for its arguments. These scripts were **not executed** in Stage 17, which prohibits experiments, so their runtime and completeness are not confirmed.
- **Stage 13**: `run13.py` requires a signed grant and about 3.0 million oracle runs. A full rerun is a compute-scale task, not a quick check.

## Step 4: reimplement

- Start from the preregistrations, `docs/EVIDENCE_SCHEMAS.md` and the claim registry's "independent procedure" fields.
- Write your own search and gate, and compare your results with the published ones.

## Step 5: replicate independently

An independent group runs the experiment on its own design and infrastructure and publishes the results, whatever they are.

**AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED · SECOND-ORDER RSI: NOT SUPPORTED · INDEPENDENT EXTERNAL REPLICATION: NOT ESTABLISHED**
