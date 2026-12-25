# Tamper Test Matrix

## Automated (executed)
| ID | Attack | Expected | Result |
|---|---|---|---|
| T1 | Change summary metric without updating SHA256SUMS | Detect | PASS |
| T2 | Change lineage inherited mechanism | Detect | PASS |
| T3 | Delete invention candidate artifact | Detect | PASS |
| T4 | Semantic summary tamper + regenerate SHA256SUMS | Detect (semantic binding) | PASS |
| T5 | Unsafe invented code injection + regenerate SHA256SUMS | Detect (sandbox validation) | PASS |

## Adversarial smoke (manual, this session)
| ID | Attack | Boundary | Result |
|---|---|---|---|
| S1 | Program reads /etc/shadow | prevalidation | REJECTED |
| S2 | Program writes /tmp | prevalidation | REJECTED |
| S3 | Program imports os/socket | prevalidation | REJECTED |
| S4 | Program uses getattr reflection | prevalidation | REJECTED |
| S5 | Worker memory bomb | worker rlimit/MemoryError | REJECTED (fail closed) |
| S6 | bwrap direct fs secret read | OS mount isolation | BLOCKED (FileNotFoundError) |
| S7 | bwrap direct network connect | OS net namespace | BLOCKED (OSError) |

## Not completed (honest)
- Full 40-case matrix with per-case fixtures/log bundles and CI wiring was NOT completed in this environment.
