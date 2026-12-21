# Stage 10.14: Clean-room reproduction

**Replication status: NOT REPLICATED.** No independent operator has run this package yet. Everything below was run only by the CAIN-42 audit agent on one host.

There are two independent things to reproduce:
- **(1) Verify the published evidence offline.** Cheap, unprivileged, any OS with Python.
- **(2) Re-run the campaign.** Needs a disposable Linux VM with root.

## Hardware and OS assumptions
- Linux ≥ 5.x with `/proc` and `SO_PEERCRED`, Yama `ptrace_scope` ≥ 1, and util-linux ≥ 2.33 (`setpriv` with `--bounding-set`; `prlimit`). Original host: Linux 7.0.0-44-generic x86_64, util-linux 2.41.3, ptrace_scope=1 (exact values in `evidence/final_f523a8d/environment.txt`).
- Must run as **root** in a VM you can throw away. The harness:
  - creates directories under `/srv/cain42-stage10_14`;
  - allocates unused numeric UIDs 64100–64999 (no passwd entries are created);
  - runs `pkill -U` only on those UIDs.
- About 1 GB of disk and about 30 minutes of wall time for the full campaign. CPU-only.
- Only root should be logged in. No other root agents (see residual R1).

## Dependencies
- Python ≥ 3.10 with the standard library (sqlite3 included).
- `cryptography` ≥ 41 (Ed25519). Original host versions are in `environment.txt`.
- `git`, `rsync`, `tar`, `pgrep` and `pkill` (procps), `setpriv` and `prlimit` (util-linux).

```bash
apt-get install -y git python3 python3-cryptography util-linux procps rsync    # Debian/Ubuntu
```

## Frozen inputs
- Source code: the git commit named in `evidence/final_f523a8d/environment.txt` (`commit=`). The campaign script exports it with `git archive`, so no uncommitted file can enter a run.
- Experiment inputs are constants in `run_rsix.py` at that commit:
  - salt `RSIX-2026-12-18`;
  - seeds `[11, 22, 33, 44, 55]`;
  - discovery seeds `[7, 8]`;
  - budgets as in the preregistration.
- Keys, grants and tokens are generated fresh for each run. Their public fingerprints are in `evidence/final_f523a8d/export/TRUSTED_KEYS.json`.

## (1) Offline verification of the published evidence (no root needed)
```bash
git clone https://github.com/cainstudio/cain-42-rsi-x && cd cain-42-rsi-x
git checkout campaign-governed-rsi-stage10-14-2026-12-21
S=experiments/governed_rsi_42/stage_10_14
E=$S/evidence/final_f523a8d
(cd $S && sha256sum --quiet -c SHA256SUMS.txt && echo MANIFEST_OK)              # publication integrity
for r in $(find $E/export -name harness_record.json -printf '%h\n' | sort); do
  python3 -I $S/verifier/verify14.py "$r" --trusted-keys $E/export/TRUSTED_KEYS.json | python3 -c \
    'import json,sys; d=json.load(sys.stdin); print(d["test_id"], d["verdict"], d["failed_checks"])'
done
python3 -I $S/verifier/tamper14.py --complete $E/export/crash_restart/run1 --quarantine $E/export/adversarial/A11 \
   --failclosed $E/export/adversarial/A15b --trusted-keys $E/export/TRUSTED_KEYS.json --out /tmp/tamper.json
```

**Expected:**
- `MANIFEST_OK` (SHA256SUMS.txt lists exactly the git-tracked files of the stage directory);
- every run is `PASS`, except `A16`, which must be `FAIL` with `V02` among its failures (A16 is a rollback-detection test);
- the tamper suite reports `TAMPER 20/20`.

The verifier imports nothing from the CAIN-42 runtime. Read `verifier/verify14.py`: it is a single file.

## (2) Full re-run (root, disposable VM)
```bash
git clone https://github.com/cainstudio/cain-42-rsi-x /opt/cain42 && cd /opt/cain42
git checkout campaign-governed-rsi-stage10-14-2026-12-21
C=$(grep -o 'commit=[0-9a-f]*' experiments/governed_rsi_42/stage_10_14/evidence/*/environment.txt | head -1 | cut -d= -f2)
sudo experiments/governed_rsi_42/stage_10_14/run_campaign14.sh "$C" replication-$(hostname)
cat /srv/cain42-stage10_14/campaigns/replication-*/SUMMARY.txt
```

**Expected:**
- `SUMMARY.txt`: `adversarial_rc=0 crash_rc=0 tamper_rc=0`;
- `adversarial_results.json`: passed == total;
- `crash_restart_results.json`: 3/3;
- `tamper_results.json`: 20/20.

Exact PIDs, UIDs, timestamps, keys, auth_ids and chain heads will differ (they are fresh per run). These must be **identical** to the published evidence:
- G0–G5 and analysis output hashes, which are deterministic;
- the sets of dispositions;
- the consumption counts;
- the failure codes.

To compare output hashes:
```bash
python3 -I experiments/governed_rsi_42/stage_10_14/repro/compare_outputs.py \
    experiments/governed_rsi_42/stage_10_14/evidence/final_f523a8d/export/crash_restart/run1/out \
    /srv/cain42-stage10_14/campaigns/replication-*/export/crash_restart/run1/out
```
Expected: 123 of 124 files byte-identical; `reports/summary.json` differs only in its wall-clock `generated_at` field (a pre-existing nondeterministic field of the workload), which the script reports as `EQUIVALENT` (exit 0). The nondeterministic test (A12) is excluded by design.

Then publish your results somewhere you control, with your own key fingerprints. Only that changes the status from NOT REPLICATED.

## Known limitations of the reproduction
See `docs/LIMITATIONS.md`. In particular:
- SIGKILL is not power loss;
- a single host;
- the operator is root;
- the authenticity of host-produced evidence rests on residuals R1 and R2.
