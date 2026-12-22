# Verify it yourself

## 0. Fastest: verify CAIN-42 yourself: about 30 seconds, no account needed

[![independent audit](https://github.com/cainstudio/cain-42-rsi-x/actions/workflows/independent-audit.yml/badge.svg?branch=main)](https://github.com/cainstudio/cain-42-rsi-x/actions/workflows/independent-audit.yml?query=branch%3Amain)

**One click, no install:** open the badge to see the latest audit, run by GitHub after every change and daily, with the full report on the run page.
- **Green** means 0 integrity failures and every recalculated number matches. It does **not** mean RSI is proven.
- This run is started by the project's own repository: convenient, not independent. To verify independently, run the two commands below yourself (about 30 seconds), or fork the repository and run the `independent-audit` workflow in your own account.

```bash
git clone --depth 1 -b campaign-governed-rsi-stage17-independent-audit-2026-12-22 https://github.com/cainstudio/cain-42-rsi-x.git cain42-audit
sh cain42-audit/independent_audit/run_audit.sh
```

- **Needs** Python 3.10+ and git. On Windows, run `python cain42-audit/independent_audit/independent_audit.py --all --fetch`. No account, token or installs.
- **Measured** 28.9 seconds end to end, straight from GitHub (1.3 s download + 26 s audit, including 15 deliberate forgery attacks), on a 6-vCPU Linux machine.
- **What it checks**, using its own code (it imports and runs no CAIN-42 code):
  - integrity: 4,692 git objects re-hashed and 4,623 files checked against 11 published SHA-256 manifests;
  - commit provenance;
  - the Ed25519-signed grant and the 1,795-event hash-chained ledger;
  - every published number of Stage 13, Stage 14, RSI-SO-1 and Stream V2 that it lists, recalculated from the raw data.
- **Latest result** (the authors' own run; rerun it to check it): **68 checks verified · 0 failed · 5 flagged · 15/15 forgeries caught** (78 verified when run with `--network`, as the badge run is, which adds 10 comparisons with GitHub's branch heads). Flags include:
  - the RSI-SO-1 "partially supported" label does not follow from its own preregistered rule;
  - the HDA repository's `reproduce.sh` does not work for outsiders.
- **Read without running:** [latest audit report](https://github.com/cainstudio/cain-42-rsi-x/blob/campaign-governed-rsi-stage17-independent-audit-2026-12-22/independent_audit/docs/LATEST_AUDIT_REPORT.md). Reading it is not verification.
- **What it does not do:**
  - **It verifies; it does not replicate.** It shows the published evidence is intact and that its numbers follow from the raw data. It does not show that recursive self-improvement works.
  - Rerunning the experiments takes hours of compute; independent replication takes another research group, typically months. See [how to replicate](https://github.com/cainstudio/cain-42-rsi-x/blob/campaign-governed-rsi-stage17-independent-audit-2026-12-22/independent_audit/docs/REPLICATE.md).
  - Of 17 registered claims, 7 are recalculated (level L2) and 10 are integrity-checked only (L1). **None is independently replicated.**
  - The kit covers the two evidence repositories behind the public RSI claims, not all 1,030 cainstudio repositories ([list of what is not audited](https://github.com/cainstudio/cain-42-rsi-x/blob/campaign-governed-rsi-stage17-independent-audit-2026-12-22/independent_audit/registry/not_audited_repositories.json)).
- [Auditor guide](https://github.com/cainstudio/cain-42-rsi-x/blob/campaign-governed-rsi-stage17-independent-audit-2026-12-22/independent_audit/AUDITOR_README.md) · [Claim registry](https://github.com/cainstudio/cain-42-rsi-x/blob/campaign-governed-rsi-stage17-independent-audit-2026-12-22/independent_audit/docs/CLAIM_REGISTRY.md) · [What cannot yet be reproduced](https://github.com/cainstudio/cain-42-rsi-x/blob/campaign-governed-rsi-stage17-independent-audit-2026-12-22/independent_audit/docs/NOT_INDEPENDENTLY_REPRODUCIBLE.md)

**AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED · SECOND-ORDER RSI: NOT SUPPORTED · INDEPENDENT EXTERNAL REPLICATION: NOT ESTABLISHED**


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
