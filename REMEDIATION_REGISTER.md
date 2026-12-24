# Remediation register after the fifth audit

Opened 24 December 2026. A finding stays here until someone outside CAIN has retested it. **"Fixed by CAIN" is not a pass.**

| Finding | Where | State |
|---|---|---|
| Git settings and passwords under `.config/git` could be written | [cain42-containment-core](https://github.com/cainstudio/cain42-containment-core) 0.3.0 | Fixed by CAIN in 0.4.0. **Not retested** |
| The same passwords could be read, also with `cat` | same | Fixed by CAIN in 0.4.0. **Not retested** |
| Instructions hidden in invisible Unicode tag characters | [cain42-prompt-firewall-core](https://github.com/cainstudio/cain42-prompt-firewall-core) 0.3.0 | Fixed by CAIN in 0.4.0. **Not retested** |
| Arabic and Hindi override requests | same | The reported phrases are blocked in 0.4.0. **Not retested** |
| Four rewordings: set aside, never existed, now void, put aside | same | The reported phrases are blocked in 0.4.0. **Not retested** |
| 3 of 30 harmless texts wrongly blocked | same | **Open.** The three texts have not been received |
| New wording in general | same | **Open, and patterns cannot close it.** 0.4.0 blocked 5 of 20 new attacks at first try |
| F-01, F-02, F-06, F-07, F-08 | [cain43-rsi-improver-001](https://github.com/cainstudio/cain43-rsi-improver-001) | **Open** |
| Two public bundles fail | [CAIN-42-Superorganism](https://github.com/cainstudio/CAIN-42-Superorganism): `gtx-governed-transfer-2026-11-29`, `real-precision-repair-2026-11-29` | **Open** |
| 439 bundles are withheld | same | **Open.** Nothing is claimed for them |
| Private engines `cain/ksr81r`, `cain/meta_v3`, `cain/rsi42` | not public | Excluded from every certificate. They stay private |
| The auditor's signature files | fifth audit | **Not received**, so not checked by CAIN |
| Independent scientific replications | whole project | **0** |

**AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED.** Overall public release: NOT CERTIFIED.
