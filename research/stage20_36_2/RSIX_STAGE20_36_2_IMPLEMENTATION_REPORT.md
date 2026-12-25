# Implementation report

> **Correction, 25 December 2026:** three ways around the check were open when this was written. They are closed in `11b4491`. [Report](RSIX_ALLOWED_CHECK_BYPASS_2026-12-25.md)

Stage 20.36.2 · baseline `e49e58dd679c0f1297c8a4c00f3d167e4bae0f54` · implementation `f59667d18ef52b843b17d60951a1cfb74e225eb1` · 2026-12-25

**Status: PARTIAL.** Starting a campaign without an approval is refused on every path that was attacked in the current engine. The CI passes on the implementation commit. One known way to calculate without approval stays open: 24 files of two frozen copies of the first engine have no check. The task was to remove every such way, so the stage is not called closed.

## What was built

- **The check is inside the calculation.** `improver/governance/permit.py: require()` stands at the start of every engine function that generates or evaluates. It does not matter who calls it. There is no variable, argument or test setting that turns it off.
- **One launcher.** `scripts/campaign_run.py` checks a signed approval, copies the approved commit into a private folder, uses up the approval and records the start in one transaction, and only then starts the program.
- **Approval and receipt, version 2**, with strict schemas. Version 1 is refused.
- **A verifier that imports nothing from RSI-X**: `verification/campaign_receipt_verifier.py`, with PASS, FAIL or INDETERMINATE.
- **A witness program** for a second machine, and a signing program for the approver's machine. Neither creates keys.
- **A rename test** that has to give exactly 0.0, and an **inventory** of all 139 program files that fails when a new one appears.
- **A CI workflow** that runs all of it.

The repository trusts nobody yet: `governance/trust.json` has no approver and no witness, so no campaign can start. This was not changed.

## Results

Local, on a clean clone of `aacf91a1585aee2f42bc1750e243d4d96e952820`. The implementation commit differs from it only in the CI workflow and these reports.

| Check | Result |
|---|---|
| Attack tests (tokens, bypass, ledger, crash, evidence, rename, paths) | 114 of 114 passed; 221 attack results recorded |
| Older verification tests | 32 of 32 passed |
| `quick_verify.sh`: published campaigns repeated and compared, forgeries, recompute | 4 of 4 passed |
| Inventory, list of allowed checks, rename test | passed |
| Checkout unchanged afterwards | yes |
| CI on the implementation commit | passed: 8 of 8 jobs in run 51811268790, 114 tests and 221 attack results; and run 51811268800 |

The default behaviour of the engine did not change: the published campaigns G0–G10 still repeat byte for byte.

## Findings of Stage 20.36.1, checked again on this commit

| Gap | Now |
|---|---|
| G-01, G-02 direct start of the campaign programs | closed |
| G-03 override by variable | closed: no override exists |
| G-04 direct call of internal functions | closed, including the operators, which this stage first missed and then found by its own scan |
| G-05 `so2.py` | not on this branch; the file is not on main |
| G-06 frozen copies | **open** |
| G-07 future scripts | closed for scripts that use the engine; unlisted files fail the inventory check |
| G-08 other launchers | closed for the engine; no operating-system wrapper |
| G-09 change of code by the same user | detected at the launcher, not preventable; see the threat model |
| G-10 fields of the receipt | closed |
| G-11 single use | closed on one machine; rollback needs the witness |
| G-12 CI | runs and passes on the implementation commit |
| G-13 rename_delta | closed: defined and enforced |
| G-14 separate machines | **open**: not implemented |

## Acceptance criteria

| # | Criterion | Met |
|---|---|---|
| 1 | Every path in the inventory | yes |
| 2 | Protected paths enforced at the calculation | yes |
| 3 | Fields bound and independently checked | yes |
| 4 | Atomic single use | yes, on one machine |
| 5 | Race and crash tests | yes |
| 6 | Mandatory attacks | yes |
| 7 | Verifier checks the evidence | yes |
| 8 | Rename test defined and enforced | yes |
| 9 | CI on the exact commit | yes: runs 51811268790 and 51811268800 |
| 10 | No path of unknown class | yes |
| 11 | Limits written down | yes |
| 12 | Frozen evidence and protected property untouched | yes |

Every line is met in its own words. The status is PARTIAL all the same: the 24 UNPROTECTED files are a known path without a check, and criterion 2 speaks only of protected paths.

## Corrections made on the way

- **The first CI run proved nothing for the attack tests.** Run 51810880008 on `aacf91a1585aee2f42bc1750e243d4d96e952820` was green, but the step passed the test output through `tee` and could not fail. This was shown with a stand-in that fails: the old step ended with 0, the corrected one with 1. The corrected step also fails on skipped tests, and each job reports its number of passed tests. Only the run on `f59667d18ef52b843b17d60951a1cfb74e225eb1` counts.
- The rename test first used control policies of which one could not behave differently at 16 looks. The control was replaced. An attack test then showed that the check could not see a dependence on the order of fields; a second policy with 40 looks was added (116 cases became 176). No case was removed.
- A damaged page in the ledger file was first accepted when it hit an unused index. The ledger now runs a full integrity check, and the test damages every page.
- Six operators and `apply_policy` could be called directly after the first commit. The inventory scan found it.
- Several expectations in the tests were wrong and were corrected; no attack was dropped.
- `verification/test_verify_release.py`, `quick_verify.sh` and `release-evidence.yml` pin the hash of the file list. That hash was updated because listed engine files changed. No recorded result changed.

## Repeat it

```
git checkout f59667d18ef52b843b17d60951a1cfb74e225eb1
python3 -m pip install pytest==9.1.1
python3 -B -m pytest -v -p no:cacheprovider tests/authorization_v2      # needs Linux, git, openssl 3
python3 -B scripts/check_execution_paths.py
python3 -B scripts/update_allowed_checks.py --check
python3 -I -S -B "$PWD/verification/name_invariance.py" --raw rename.json
python3 -B -m unittest discover -s verification -p 'test_*.py'
bash quick_verify.sh --commit $(git rev-parse HEAD)
```

Changed files: `CHANGED_FILES.json`. Raw output: `evidence/`. Hashes: `SHA256SUMS`.

AGI NOT ESTABLISHED. RSI EXPERIMENTAL. LEVEL E NOT ESTABLISHED. FULL RSI-X LOOP NOT ESTABLISHED. INDEPENDENT EXTERNAL REPLICATIONS: 0.
