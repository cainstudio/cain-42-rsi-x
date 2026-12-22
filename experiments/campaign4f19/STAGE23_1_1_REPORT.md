# STAGE23_1_1_REPORT — Freeze Diagnostic Experiment Protocol

Status: **PARTIAL/PASS-SCOPED** (protocol frozen/validated; experiment NOT executed)
Starting commit (verified): `70a57b5` (stage19-full-rsi-closure-2026-12-22)

## Requirements

| Requirement | Verdict | Evidence |
|---|---|---|
| Historical 4F.18/4F.19 evidence preserved unchanged | PASS | No historical result files modified; hashes preserved in `experiments/campaign4f19/STAGE4F18_EVIDENCE_HASHES.json` |
| Exposed 4F.18 holdout not reused as fresh confirmation | PASS | PREREG uses new salt `RSIX-C4-DIAG-V2-2026-12-23` and new seeds [101,103]/[211,223,227]; validator rejects exposed 4F.18 salt/seeds |
| Preregistration created | PASS | `experiments/campaign4f19/PREREG_DIAGNOSTIC_V2.json` |
| Hypothesis defensible / limitation stated | PARTIAL | Diagnostic non-inferiority/disadvantage hypothesis (not superiority claim). Rationale tied to 4F.18 negative result; causal cause not claimed. |
| SESOI/statistics/budgets/decision rules frozen | PASS | SESOI=-0.02; bootstrap RNG/seed/stream/samples/CI/test specified; SUPPORTED/NOT_SUPPORTED/INCONCLUSIVE/INVALID rules defined |
| Protocol validation script + positive/negative tests | PASS | `validate_prereg.py`, `test_validate_prereg.py` (7 checks all PASS) |
| SHA-256 frozen and independently verified | PASS | `PREREG_DIAGNOSTIC_V2.sha256`, `PREREG_DIAGNOSTIC_V2_MANIFEST.json` (independent_verify_match=true) |
| Committed/pushed before any new confirmatory evaluation | PASS (intent) | Commit created before running any evaluation |
| Remote HEAD verified | PENDING (recorded after push) | see git output |

## Not done (by design)
- Diagnostic experiment NOT executed.
- No solver/improver improvement, RSI closure, or Stage 42 claim.

## Artifacts
- `experiments/campaign4f19/PREREG_DIAGNOSTIC_V2.json`
- `experiments/campaign4f19/PREREG_DIAGNOSTIC_V2.sha256`
- `experiments/campaign4f19/PREREG_DIAGNOSTIC_V2_MANIFEST.json`
- `experiments/campaign4f19/validate_prereg.py`
- `experiments/campaign4f19/test_validate_prereg.py`
