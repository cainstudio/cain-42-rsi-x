# Clean-Environment Reproduction (same operator)

Clean clone of `campaign4c-instrumented-discovery-2026-12-20@505ebe3` into `/tmp/rsix_4f_clean`.

| Check | Result |
|---|---|
| C3 verifier | PASS |
| C3 delta recompute == stored | PASS |
| C4C verifier | PASS_AFTER_FIX (caught __pycache__ SHA256SUMS packaging bug; fixed in 505ebe3) |
| Evidence graph verifier | PASS |
| Research controller validate | PASS |
| Controller adversarial fail-closed tests | PASS (6/6) |

This is a reproducibility test by the same operator, not independent external replication.
