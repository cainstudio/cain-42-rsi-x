# CAIN-42: what changed after the second Grokbot audit

> **Older page, kept as a record.** The third audit has happened since. Current state: [FOURTH_SCAN_README.md](FOURTH_SCAN_README.md).

The second audit (December 2026) ended **ADVERSE**. This page answers its 15 areas one by one. Fixes were written and tested by CAIN on 23 and 24 December 2026. **No outside person has checked them, and only the auditor can change the opinion.**

**AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED · SECOND-ORDER RSI: NOT SUPPORTED · INDEPENDENT SCIENTIFIC REPLICATION: NOT OBTAINED**

## The 15 areas

| # | Area | State | Repository | How to check |
|---|---|---|---|---|
| 1 | Prompt firewall bypasses | **OPEN.** Still misses many attacks. Marked "do not rely on this" | cain42-prompt-firewall-core | README table |
| 2 | NaN and infinity in policy inputs | Fixed | cain42-budget-guard-core, cain42-trustledger-core | tests |
| 3 | Action Gate authorization and paths | Fixed | cain42-action-gate-core, cain42-gate | `tests/test_second_audit.py` |
| 4 | Case, whitespace, traversal, sudo | Fixed in source; the old MCPGate releases stay bypassable and say so | cain42-mcpgate-core, cain42-action-gate-core | `./verify.sh` |
| 5 | Keystone forgeable bundles | Fixed: bundles must be signed. The signer can still record a false result, and the code screen can still be evaded | cain42-keystone | tests |
| 6 | Hash-chain truncation and rollback | Fixed against anyone without the key. A complete old copy is caught only with a head stored elsewhere | cain42-action-gate-core, cain42-action-receipt-core, cain42-governance-attack-suite, aether-33-core | tests |
| 7 | Receipt replay | Fixed | cain42-action-receipt-core, cain42-mcpgate-core | tests |
| 8 | Tenant and identity binding | Fixed; needs tokens configured | aether-33-core, cain42-agent-lease-core, cain42-action-receipt-core | tests |
| 9 | Parent-policy lineage | Consistent, G0 to G10 | this one | `verification/verify_release.py` |
| 10 | Verifier accepts forged lineage and statistics | Fixed | this one | next section |
| 11 | RSE-3 Grid2D numbers differ | Explained and reproducible: a CPU-time rule in the engine | cain42-rse-3-inverse-cv-study | `verifier/replay_engine.py` |
| 12 | Superorganism manifest | Hashes fixed. 439 of 698 bundles **are not public**, so the audit script ends INCOMPLETE | CAIN-42-Superorganism | `audit_cain42.sh` |
| 13 | Withheld engines | **OPEN, owner's decision.** Tests that need them cannot be run by outsiders | cain43-rsi-improver-001 | `AUDIT_FINDINGS_STATUS.md` |
| 14 | Production authorization and recovery | **OPEN.** There is no public production system. Local recovery of interrupted approvals was added | cain42-mcpgate-core | tests |
| 15 | Independent observer and keys | **OPEN.** All keys belong to CAIN. MCPGate, Rollback Guard and Approval Workflow can now require each approver's own key | cain42-mcpgate-core | tests |

Findings F-01 to F-12 are answered in [cain43-rsi-improver-001](https://github.com/cainstudio/cain43-rsi-improver-001), file `AUDIT_FINDINGS_STATUS.md`.

## The verifier in this repository

The audit changed G10's parent from 9 to 7, raised the statistics by 0.2, regenerated the checksums, and the old verifier still said OK. That was a real defect: it read files and believed them.

`verification/offline_verifier.py` now checks all eleven generations and **runs both campaigns again**. All 200 files they write must be identical to the published ones. That also shows the published figures come from this code.

```sh
python3 -B verification/offline_verifier.py            # about 15 seconds, no packages, no network
python3 -B verification/tamper_tests/tamper_test.py    # 8 forgeries, 6 with regenerated checksums; about 30 seconds
bash quick_verify.sh
```

Needs Python 3.12 or newer. Checked on 3.12, 3.13 and 3.14.

**One thing we found while doing this.** The published G0 to G5 results came from an earlier version of the code, before one search operator and two templates were added for G6 to G10. `verification/reexecute.py` recreates that version. Today's code run on G0 to G5 gives a second-order difference of +0.0425 (95% interval +0.004 to +0.081) instead of the published +0.0098 (-0.031 to +0.050). We do not claim either figure.

**The second-order results have deeper problems, which CAIN found on 23 December 2026.** A policy's name changes its score, because the name seeds the random numbers. The later 30-episode test (+0.005, -0.021 to +0.031) chose between four identical policies, and one "preregistration" was committed after its result. **None of the three results supports second-order RSI.** Details: [correction](experiments/second_order_correction_2026-12-23/README.md). Reproducing these numbers shows where they came from, not that they mean anything.

**What the verifier cannot show.** Someone who changes the code and its results together passes. Compare the commit with one you got elsewhere. The hash list has not been signed by anyone outside CAIN.

**Known failing workflow.** On the audit-kit branch `stage17-kit-integrity-2026-12-23`, the old `verify-evidence` workflow fails, as it did on the December 22 version. That branch was cut from an older research branch, and its copies of `status.json` and `verification/SHA256SUMS.txt` are out of date (4 listed files differ). They are left as they were. The kit has its own checksum list and does not use them for its own integrity check. Use `main` for the current files.

## What this does not claim

Rerunning our code gives our numbers again. It is not independent replication, and it does not show that the tasks mean anything outside this synthetic setting.
