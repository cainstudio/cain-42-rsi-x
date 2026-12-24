# CAIN-42: what changed after the third Grokbot audit

> **Older page, kept as a record.** The fourth audit has happened since. Current state: [FIFTH_SCAN_README.md](FIFTH_SCAN_README.md).

The third audit (24 December 2026) gave no PASS: A1, A3 and A4 **QUALIFIED**, A2 and A5 (overall) **ADVERSE**. The fixes below were written and tested by CAIN the same day. **Nobody outside CAIN has retested them, and only the auditor can change the opinion.**

**AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED · SECOND-ORDER RSI: NOT SUPPORTED · INDEPENDENT SCIENTIFIC REPLICATION: NOT OBTAINED**

## A1: rerunning the two campaigns

| Finding | State | Check |
|---|---|---|
| G0 to G5 came from a patched reconstruction | **Fixed.** The original 12 files are in `verification/first_campaign_code`, run unmodified. Each matches the hash published on 19 December | `python3 -B verification/reexecute.py` (about 25 seconds) |
| G6 to G10 started from the published G5 | **Fixed.** They start from the G5 the same run just produced, and all old outputs are deleted first | same command |
| 250 of 450 output files are never regenerated | **Separated, not regenerated.** The claim covers 200 files. The others are listed with a reason | [verification/NOT_REGENERATED.md](verification/NOT_REGENERATED.md) |

## A2: forged copies

`quick_verify.sh` now starts with `verification/authenticate.py`. It takes the commit id from GitHub or from you, never from the folder, and compares **every** file with it. If anything was edited, added or removed, it runs nothing else.

| Forgeries | State |
|---|---|
| F07, F08, F09, F11, F13, F15, F19, F20, F23, F24, F25, F26 | Refused. `verification/test_authenticate.py` repeats them |
| F18, presenting an older version | Refused by the new script. **The older version's own script still accepts itself**; that cannot be repaired afterwards |
| Extra generation such as G11 | Also refused by `verify_release.py` |

**What remains.** Someone who gives you the folder can replace this script too. Clone from GitHub yourself, or compare the ids by hand as in [QUICK_VERIFY.md](QUICK_VERIFY.md).

## A3: RSE-3 Grid2D

**Fixed.** The Grid2D rows were published again from the unmodified engine: 880 of 880 match in five of five runs by CAIN. The first version stays as a record, with an erratum. The engine still has a CPU-time rule, so a slow machine could decide one macro differently; the script then says so.

Check in [cain42-rse-3-inverse-cv-study](https://github.com/cainstudio/cain42-rse-3-inverse-cv-study): `python3 -B verifier/run_unmodified.py` (about 10 seconds).

## A4: security libraries

| Repository | Version | State |
|---|---|---|
| [cain42-mcpgate-core](https://github.com/cainstudio/cain42-mcpgate-core) | 0.4.0 | MG-06, MG-07, MG-17 (MG3-20D) and MG3-09 fixed: strictest rule wins, approver keys required, repeated JSON keys refused |
| [cain42-containment-core](https://github.com/cainstudio/cain42-containment-core) | 0.2.0 | All eight probes refused. It decides, it does not enforce: use a sandbox as well |
| [cain42-rollback-guard-core](https://github.com/cainstudio/cain42-rollback-guard-core) | 0.3.0 | RB-01 to RB-03 fixed: one person under two spellings, replay after restart |
| [cain42-approval-workflow-core](https://github.com/cainstudio/cain42-approval-workflow-core) | 0.3.0 | AW-01 fixed: look-alike names refused |
| [cain42-budget-guard-core](https://github.com/cainstudio/cain42-budget-guard-core) | 0.2.0 | BG-01 fixed: amounts are added exactly |
| [cain43-rsi-improver-001](https://github.com/cainstudio/cain43-rsi-improver-001) | branch `audit-fixes-2026-12-24` | F-04 remainder fixed. **F-01, F-02, F-06, F-07 and F-08 are open**; see its `AUDIT_FINDINGS_STATUS.md` |

## A5: overall

| Finding | State |
|---|---|
| Prompt firewall, five of ten attacks passed | Those five are blocked in [0.2.0](https://github.com/cainstudio/cain42-prompt-firewall-core). **Still open:** a pattern list can be worded around. Do not rely on it |
| Six libraries unchanged since the second scan | Reviewed and fixed: pii-redactor, quorumseal, policy-algebra, session-audit, webhook-sig, credscope (`cain42-…-core`) |
| cain-42-keystone, cain-42-mcpgate, cain42-common-core unchanged | They hold evidence and research, not a security library. Reviewed, not changed |
| Superorganism audit ends INCOMPLETE | It now covers the 259 public bundles only and says that nothing is claimed for the other 439 |
| Engines withheld | **Open, owner's decision.** They are trade secrets. Results that need them are CAIN's word only |
| No independent replication, no production system, science unsupported | **Open.** Code changes cannot fix this. Only outside people and new studies can |

## What this does not claim

Rerunning our code gives our numbers again. That is not independent replication, and it does not show that the tasks mean anything outside this synthetic setting.
