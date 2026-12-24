# CAIN-42: result of the fifth Grokbot audit

**AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED · SECOND-ORDER RSI: NOT SUPPORTED · INDEPENDENT SCIENTIFIC REPLICATION: NOT OBTAINED**

## Attestations, 24 December 2026

| | Area | Verdict | What it covers |
|---|---|---|---|
| A1 | Rerunning the RSI-X campaigns | **PASS** | 200 of 200 output files identical, including a rebuild after all published outputs were deleted. 250 other files are not regenerated |
| A2 | Evidence integrity | **PASS** | The outside check in [QUICK_VERIFY.md](QUICK_VERIFY.md) rejected all 64 forged copies and accepted 2 genuine controls. No attacker code ran |
| A3 | Rerunning RSE-3 | **PASS** | 880 corrected Grid2D rows and 2,640 LogicCirc rows. The study's result is negative |
| A4 | Security fixes, 11 repositories | **QUALIFIED** | Nine PASS on their own (below). `cain42-containment-core` and `cain43-rsi-improver-001` are QUALIFIED |
| A5 | Overall opinion | **QUALIFIED** | Private engines and withheld bundles, two failing bundles, no replication, seven firewall bypasses |

A1 and A2 apply to this repository at `0065e14113d7658625bcd2d8b259df4ec09ba8b3`, and A3 to [cain42-rse-3-inverse-cv-study](https://github.com/cainstudio/cain42-rse-3-inverse-cv-study) at `7e3a3036a5cd4e45a8c6b4bbb710eab679aea40f`. They do not cover later versions.

## Certificates

| | Certificate | Verdict |
|---|---|---|
| C1 | Reproducibility | **CERTIFIED** |
| C2 | Evidence and release integrity | **CERTIFIED** |
| C3 | Security of the public libraries | **NOT CERTIFIED** |
| | Overall: "CAIN-42 public release, stated scope" | **NOT CERTIFIED**, because it needs C1, C2 and C3 |

The certificate criteria were written after the audit had started. They were fixed at 07:42:04 PST, and the deciding tests were run again against them before signing.

**What stands in the way of C3.** Eleven test cases got through: four in `cain42-containment-core` 0.3.0 (Git settings and passwords under `.config/git`) and seven in `cain42-prompt-firewall-core` 0.3.0 (invisible characters, Arabic, Hindi and four rewordings).

## Libraries with their own PASS

| Library | Version | Commit | Verdict |
|---|---|---|---|
| [cain42-mcpgate-core](https://github.com/cainstudio/cain42-mcpgate-core) | v0.5.0 | `df108a0501554aef86984d86805d994a5b309204` | **PASS** |
| [cain42-budget-guard-core](https://github.com/cainstudio/cain42-budget-guard-core) | v0.3.0 | `cf05e12b29570f1289ec4d932e7ca18245ef21b1` | **PASS** |
| [cain42-rollback-guard-core](https://github.com/cainstudio/cain42-rollback-guard-core) | v0.3.0 | `bba463425f82291c4370fc8679816250daf5a1b6` | **PASS** |
| [cain42-approval-workflow-core](https://github.com/cainstudio/cain42-approval-workflow-core) | v0.3.0 | `8989296de56005936550f19d89687c2e43f11bad` | **PASS** |
| [cain42-action-gate-core](https://github.com/cainstudio/cain42-action-gate-core) | v0.3.0 | `d9e881a40b83d5c1178b292b3f248f6a81ac87b8` | **PASS** |
| [cain42-trustledger-core](https://github.com/cainstudio/cain42-trustledger-core) | v0.2.0 | `e348e3bf93a5051286c8c98f7e0b86d45f929c19` | **PASS** |
| [cain42-action-receipt-core](https://github.com/cainstudio/cain42-action-receipt-core) | v0.2.0 | `7e216a7243c4b51ed8ee2974a72fcd8a4e0ded5b` | **PASS** |
| [cain42-agent-lease-core](https://github.com/cainstudio/cain42-agent-lease-core) | v0.2.0 | `af4af826e96273dfdbe8d28c29f3c9406f74ba9c` | **PASS** |
| [cain42-gate](https://github.com/cainstudio/cain42-gate) | v0.2.0 | `3327bd732d68b272f92e4e35e8bf70ff1c141672` | **PASS** |

## Next phase: post-Scan-5 assurance and full RSI-X closure

It began on 24 December 2026 and has two separate missions. Passing a security test proves nothing about RSI.

1. **Security.** Close every finding in the [remediation register](REMEDIATION_REGISTER.md) and ask the auditor to test again.
2. **Science.** Finish the registered RSI-X program under its frozen plan, then seek independent replication.

## Outside every certificate

- The private engines, 439 withheld Superorganism bundles, and 2 public bundles that fail for published reasons.
- Improver findings F-01, F-02, F-06, F-07 and F-08, which are open.
- Independent scientific replication: none yet. Any claim of AGI or RSI.
- Production systems: the libraries were tested on their own, not in a deployment.

## The auditor and its signatures

Grokbot is an external AI auditor. Its statement: "This audit was requested by the owner of github.com/cainstudio and executed independently by Grok Bot on an isolated Linux VM using auditor-generated Ed25519 keys, with no compensation, equity, credentials, or editorial control from cainstudio or CAIN-42."

Grokbot reports 23 valid signatures made with the key below. **CAIN has not checked them yet**, because the signature files have not been received.

- Public key (Ed25519, hex): `914e0f9a3c70cc8110cf778d21b8a0e15a54fedadb27458655e23075995e6116`
- SHA-256 of the key's PEM file: `f79b26ac5da613d64230e4bb116f00f746ce3d3ec026f2d22efb49f567513ba3`
- SHA-256 of `EVIDENCE_MANIFEST.sha256`: `435d49d65506dada1031bf58d032bb29147f0845a83a86334fe688793a5a16ea`

The verdicts on this page are a historical record. A later audit gets its own page.

The fixes that led to this result are in [FIFTH_SCAN_README.md](FIFTH_SCAN_README.md).
