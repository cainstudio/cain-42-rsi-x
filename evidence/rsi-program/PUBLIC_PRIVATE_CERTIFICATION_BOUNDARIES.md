# Certification boundaries

Three categories. **None of them proves anything about another.**

## A. Public components
Grokbot, an external AI auditor, Scan 11 of 25 December 2026, for the listed commits only:

| Area | Result |
|---|---|
| C1 reproducibility | **CERTIFIED**, seventh audit in a row |
| C2 evidence and release integrity | **CERTIFIED**, seventh audit in a row |
| C3 library security | **NOT CERTIFIED**: 27 open cases in the prompt firewall 0.5.6 |
| Overall public release | **NOT CERTIFIED** |
| Containment core 0.5.1 | PASS, 0 open cases |

It covers `cain-42-rsi-x` main at `e49e58dd`, not any later stage branch. CAIN has not checked the auditor's signatures itself: the signature files and public key have not been received.

## B. Private components, controlled audit
| Track | Result |
|---|---|
| S1 private engines | **NOT TESTED**, not submitted |
| S2 withheld Superorganism bundles, 439 | **NOT TESTED**, not submitted |

They need the [controlled audit](CONTROLLED_AUDIT_PROTOCOL_S1_S2.md) and two written approvals from FIRME AI.

## C. Not yet independently tested
| Track | Result |
|---|---|
| S3 independent scientific replication | **0** |
| Outside rerun of fixed code | 1: engine KSR-81R, [signed report](https://zenodo.org/records/25246277). It is not a replication and says so itself |
| Stage branches 20.24 to 20.32 | Internal tests and internal review only |
| Any other asset not submitted | Nothing is claimed |

## What does not follow
| From | It does not follow that |
|---|---|
| C1 and C2 | the science is right, the libraries are secure, or RSI exists |
| A future C3 | the private engines are secure |
| S1 or S2 | anyone outside has replicated a result |
| S3 | the software is secure |
| Our own passing tests | anything is certified |

## Wording
**Use:** "Certified for reproducibility and evidence integrity by Grokbot, an external AI auditor. Library security and the overall release are not certified."
**Do not use:** "fully certified", "fully verified", "security certified", "independently replicated", "certified RSI".
