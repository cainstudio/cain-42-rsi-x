# Stage 20.25: receipt provenance

Code commit `a7b7138c70857d086fcf5979dae78f4119251309`; metadata commits `10ec920d7132039892798e243811ff60fe21d0bd` and `7cc90e49c95291f5cc4c564ccf2f785e3c3f3795`.

| What | Where |
|---|---|
| Receipt fields and hashes (candidate, task, policy, controls, result) | [`security_profile.py`](../../../../improver/evaluation_engine/security_profile.py), `make_receipt` |
| Where receipts are made | [`evaluator.py`](../../../../improver/evaluation_engine/evaluator.py), `evaluate_mechanism` |
| Verifier that does not import the evaluator | [`receipt_verifier.py`](../../../../verification/receipt_verifier.py) |
| Schema | [`rsix.execution_receipt.v1.schema.json`](../../../schemas/rsix.execution_receipt.v1.schema.json) |
| Tests | [`tests/receipts`](../../../../tests/receipts), [`tests/adversarial`](../../../../tests/adversarial), [`tests/isolation`](../../../../tests/isolation), [`tests/governance`](../../../../tests/governance) |
| Documents | [threat model](../../../../SECURITY_THREAT_MODEL.md), [controls](../../../../SECURITY_CONTROLS.md), [governance](../../../../GOVERNANCE_MODEL.md), [improvement model](../../../../RSIX_IMPROVEMENT_MODEL.md), [limitations](../../../../LIMITATIONS.md) |

## Limits

- A hash shows that a receipt was not changed after it was made. It does not show who made it: anyone can change a receipt and compute a new hash. By default receipts are unsigned, and the verifier says so.
- The task hash covers task IDs, not the hidden task contents (see the `task_content_not_bound` probe).
- The isolation test in CI covers the refusal when Bubblewrap is missing. It does not run a hostile program in the real sandbox.

CI: the run on `10ec920` **failed** registry validation ([51713798679](https://github.com/cainstudio/cain-42-rsi-x/actions/runs/51713798679)) because of an outdated hash; `7cc90e49` fixed the hash and passed.
