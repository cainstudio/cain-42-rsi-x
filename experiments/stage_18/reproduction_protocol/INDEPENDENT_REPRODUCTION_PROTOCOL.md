# Independent reproduction protocol (for a party not connected to the project)

REVIEW PROPOSAL — NOT FROZEN — NOT AUTHORIZED

AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED · SECOND-ORDER RSI: NOT SUPPORTED · INDEPENDENT EXTERNAL REPLICATION: NOT ESTABLISHED

Terms:
- **Reproduction (L3):** you re-run the published code on the frozen inputs and get the published results.
- **Replication (L4):** you design and run your own experiment testing the same claim.

Integrity checks and recalculations by this project are neither.

## 0. Independence record (publish it with your results)

State:
- who you are;
- your affiliation;
- any relationship with or payment from the project;
- that nobody from the project edited your report.

## 1. Integrity first (about 30 s)

```
git clone --depth 1 -b campaign-governed-rsi-stage18-independent-reproducibility-2026-12-22 https://github.com/cainstudio/cain-42-rsi-x.git cain42-audit
sh cain42-audit/independent_audit/run_audit.sh
```

Expect 0 FAILED. Read every FLAGGED item.

## 2. Reproduce RSI-SO-1 rows (about 80 s on 4 cores)

```
git clone https://github.com/cainstudio/cain42-hda1-stream-v2-rsi-evidence.git hda
python3 -I -B cain42-audit/experiments/stage_18/hda_reproduction/replay_rsi_so1.py --hda hda --work $(mktemp -d)
```

- Pass condition, fixed in advance: `"result": "IDENTICAL"` with 160/160 rows.
- Report your OS, Python version, the exact output JSON and its SHA-256.
- **Do not** run `second_order_rsi.py` directly: it starts a new study and contacts external services.

## 3. Recalculate statistics from raw rows

Use your own code, not the kit. Inputs:
- HDA-1: `cain-42-rsi-mission-2026-12-12` `artifacts_hda/HDA1_RAW_RESULTS.json` and `HDA1_PREREGISTRATION.json`;
- RSI-SO-1: `CAIN_SECOND_ORDER_RSI_RESULTS.json` `raw_rows`.

Apply each preregistered rule verbatim. Compare with `claims/EVIDENCE_MATRIX.md`.

## 4. Replication (L4)

Design your own test of the claim. The benchmarks and arms were authored by the project, so an L4 test should use tasks you did not receive from it. Preregister it publicly before running.

## 5. Reporting

- Publish the report yourself.
- Send the link (not the file) to the project.
- The project records your report's hash in `review/REVIEWER_RESPONSES.json` and may not edit it.
- Negative results are reported with the same prominence as positive ones.
