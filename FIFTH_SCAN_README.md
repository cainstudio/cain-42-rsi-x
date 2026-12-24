# CAIN-42: result of the fourth Grokbot audit and what changed since

**AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED · SECOND-ORDER RSI: NOT SUPPORTED · INDEPENDENT SCIENTIFIC REPLICATION: NOT OBTAINED**

## Verdicts of the fourth audit, 24 December 2026

| | Area | Verdict | What it covers |
|---|---|---|---|
| A1 | Rerunning the two campaigns | **PASS** | 200 output files of this repository at `12d70311bca8c8db637614bedacda79dcd83032d`. 250 other files are not regenerated |
| A2 | Evidence integrity | **QUALIFIED** | same commit |
| A3 | Rerunning RSE-3 | **PASS** | [cain42-rse-3-inverse-cv-study](https://github.com/cainstudio/cain42-rse-3-inverse-cv-study) at `7e3a3036a5cd4e45a8c6b4bbb710eab679aea40f`. The study's result is negative |
| A4 | Security fixes, 11 repositories | **QUALIFIED** | |
| A5 | Overall opinion | **QUALIFIED** | |

**A PASS means that rerunning CAIN's code gives CAIN's published numbers.** The auditor states that this is not independent scientific replication and supports no claim of AGI, RSI or second-order RSI. The verdicts apply to those commits, not to later ones.

## What changed since

Fixed and tested by CAIN. **Nobody outside CAIN has retested these changes.**

| Finding | State | Where |
|---|---|---|
| A2: the manual check accepted F35, F39, F47, F48, and `git status` could start a program (F36) | **Fixed.** The guide now has a fresh copy check the folder, and warns against `git status` in it | [QUICK_VERIFY.md](QUICK_VERIFY.md), `verification/test_authenticate.py` |
| A2: an empty extra folder was not noticed by `authenticate.py` (F28) | **Fixed.** Refused | same |
| A2: a folder's own script can vouch for itself (F18, F41, F42) | **Cannot be fixed inside the folder.** The outside check above refuses all three | same |
| Containment: submodule hooks, `git status -c` | **Fixed** in 0.3.0 | [cain42-containment-core](https://github.com/cainstudio/cain42-containment-core) |
| Budget guard: parallel threads exceeded the limit | **Fixed** in 0.3.0 | [cain42-budget-guard-core](https://github.com/cainstudio/cain42-budget-guard-core) |
| MCPGate MG-17: optional mode in which the gateway signs | **Removed** in 0.5.0 | [cain42-mcpgate-core](https://github.com/cainstudio/cain42-mcpgate-core) |
| CredScope: `evil.com/.github.com` | **Fixed** in 0.2.1 | [cain42-credscope-core](https://github.com/cainstudio/cain42-credscope-core) |
| Prompt firewall: five new prompts passed | Those five are blocked in 0.3.0. **Still open:** wording can always be changed. Do not rely on it | [cain42-prompt-firewall-core](https://github.com/cainstudio/cain42-prompt-firewall-core) |
| PII redactor: `[at]`/`[dot]` addresses, AWS key ids | **Added** in 0.3.0 | [cain42-pii-redactor-core](https://github.com/cainstudio/cain42-pii-redactor-core) |
| Policy algebra: `glob` is case-sensitive, so a deny rule can miss `ADMIN1` | **Added** in 0.3.0: `iglob` ignores case | [cain42-policy-algebra-core](https://github.com/cainstudio/cain42-policy-algebra-core) |
| Improver: unusable gate limits such as `delta=-inf` were accepted | **Fixed** on `main` | [cain43-rsi-improver-001](https://github.com/cainstudio/cain43-rsi-improver-001) |
| Thread safety elsewhere, found by CAIN | **Fixed** in webhook-sig 0.2.1 and quorumseal 0.3.1 | their `tests/test_parallel.py` |

## Still open

- **MCPGate, rollback guard, session audit:** someone who can write to their database or log files can undo a used approval or cut a log. Protect those files, and keep a copy of the latest log head elsewhere.
- **Engines** are private. Results that need them are CAIN's word only.
- **439 Superorganism bundles** are withheld, and 2 of the 259 public ones fail for published reasons.
- **Improver findings** F-01, F-02, F-06, F-07 and F-08: see [cain43-rsi-improver-001](https://github.com/cainstudio/cain43-rsi-improver-001).
- **No independent replication and no public production system.**
