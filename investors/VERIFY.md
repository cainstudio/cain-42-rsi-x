# Verify it yourself

Everything below runs with Python 3 and git on a fresh clone. There is no network access beyond the clone and nothing to
install, except `cryptography` for the Stage 10.14 verifier. The expected outputs are what the project observed from an
anonymous clone on 2026-12-21. A different result is a finding: please report it.

## 1. Main branch: artifact integrity
```bash
git clone https://github.com/cainstudio/cain-42-rsi-x && cd cain-42-rsi-x
python3 -I verification/offline_verifier.py --root .          # expected: "ok": true, "n_checks": 65, "n_errors": 0
python3 -I verification/tamper_tests/tamper_test.py --root .  # expected: "ok": true
```
Integrity checks show the files are the published ones. They do not show that a result is scientifically true.

## 2. Stage 10.14: governance evidence (re-run the offline verifier on the published runs)
```bash
git checkout campaign-governed-rsi-stage10-14-2026-12-21
cd experiments/governed_rsi_42/stage_10_14
sha256sum --quiet -c SHA256SUMS.txt && echo MANIFEST_OK      # expected: MANIFEST_OK (6907 files)
E=evidence/reverify_10b06e0
for r in $(find $E/export -name harness_record.json -exec dirname {} \;); do
  python3 -I verifier/verify14.py $r --trusted-keys $E/export/TRUSTED_KEYS.json | python3 -c 'import sys,json;d=json.load(sys.stdin);print(d["test_id"],d["verdict"])'
done                                                            # expected: 28 runs; all PASS except A16 = FAIL (by design: rollback detected)
python3 -I verifier/tamper14.py --complete $E/export/crash_restart/run1 --quarantine $E/export/adversarial/A11 \
  --failclosed $E/export/adversarial/A15b --trusted-keys $E/export/TRUSTED_KEYS.json --out /dev/stdout | tail -1   # expected: TAMPER 20/20
```
These rerun the project's verifier on the project's evidence. Re-running the experiments themselves needs root (one fresh
unprivileged user ID per execution); see `repro/REPRODUCE.md` on that branch.

## 3. Stage 11: finding E0 (legacy evaluator degeneracy)
```bash
git checkout campaign-governed-rsi-stage11-2026-12-21
python3 -I experiments/stage_11/E0_legacy_degeneracy.py /tmp/e0.json
# expected: DEGENERATE_ON_ORIGINAL_DOMAINS {'E0-a': 0.1515, 'E0-b': 0.1145, 'E0-c': 0.1551}
```

## 4. Earlier RSI-X results
```bash
git checkout main
python3 -I experiments/higher_order_rerun_2026-12-20/independent_recompute.py
```
See [`QUICK_VERIFY.md`](../QUICK_VERIFY.md) for its expected output.

## 5. Stage 15 rev3 review proposal (documents and calculations, not experimental evidence)
```bash
git checkout campaign-governed-rsi-stage15-review-2026-12-21
python3 -I -B experiments/stage_15_proposal/rev3/verify15_rev3.py .   # about 8 minutes
# expected: "passed": 27, "total": 27
```
This re-runs every power, threshold, audit and numerical-test script and compares the output byte for byte. A pass shows the proposal is intact and its arithmetic reproducible. It does not show that any hypothesis is true.

## 6. Stage 15 rev4 review and rev5 handoff (documents and calculations, not experimental evidence)
```bash
git checkout campaign-governed-rsi-stage15-rev5-handoff-2026-12-22
python3 -I -B experiments/stage_15_proposal/rev5_handoff/verify15_rev5.py .   # seconds; expected "passed": 40, "total": 40 with --remote, 35 without
python3 -I -B experiments/stage_15_proposal/rev4/verify15_rev4.py .           # about 7 minutes, run as root; expected 36/36 (40/40 with --remote on the rev4 branch)
```
The rev5 check confirms the handoff is complete, consistent with the rev4 outputs, leaves every operator decision and signature blank, and changes nothing earlier. A pass is not a review.

## 7. Stage 16 review preparation (documents only)
```bash
git checkout campaign-governed-rsi-stage16-review-2026-12-22
python3 -I -B experiments/stage_16_review/verify16.py . --remote   # seconds; expected "passed": 43, "total": 43 (38 without --remote)
```
This checks the Stage 16 files and their consistency with the rev4 record and rev5 roadmap. It confirms that every operator decision and signature is blank and that no earlier evidence changed. A pass is not a review.

## Independent replication
None has been reported. To submit one, follow [`EXTERNAL_REPLICATION_PACKAGE.md`](../EXTERNAL_REPLICATION_PACKAGE.md).
