# RSIX Adversarial Test Report (Partial)

Date: 2026-12-25. Local run only (no CI run ID).

## Executed
| Suite | Result | Evidence |
|---|---:|---|
| `tests_governance/test_adversarial_governance.py` | 31/31 PASS | local console run |
| `tests_governance/test_stage20_37_binding.py` | 5/5 PASS | `tests_governance/stage20_37_binding_report.json` |
| `tests_governance/test_metric_validity.py` | 6/6 PASS | `tests_governance/metric_validity_report.json` |

## Covered by new tests
- Missing authorization (run_campaign2.py, run_rsix.py run) => blocked.
- Confirmatory legacy override => blocked.
- Durable nonce replay across gateway restart => denied.
- Dev legacy override warns (non-confirmatory only).

## NOT covered / OPEN
- Forged signature/wrong approver for new campaign receipt helper (unit tests needed).
- Expired/replayed campaign receipt v2 helper.
- Concurrent receipt consumption race.
- Commit substitution / dirty worktree / manifest substitution / protocol substitution / campaign-id substitution / action-type substitution via campaign receipt.
- Path manipulation / direct script execution beyond two scripts / subprocess bypass / alternate launcher / worker-level bypass.
- DB tampering / crash recovery / uncertain execution states.
- `rename_delta == 0.0` CI requirement (not investigated/implemented).

## Conclusion
Adversarial coverage is partial. No claim that all unauthorized paths fail closed.
