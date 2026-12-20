# Authorization Architecture (Campaign 4F.2)

## Canonical gate (selected)
- **Canonical candidate:** `experiments/campaign4f1/authorization_gate.py` (HMAC-SHA256, external key path, revocation list, external approver check, expiry, budget, experiment/prereg/config binding).
- Reason: stronger than `experiments/campaign4f/execution_gate/runner_gate.py` (which lacks signature verification).

## Legacy gate
- `experiments/campaign4f/execution_gate/runner_gate.py` (non-HMAC, structural checks only). Status: **LEGACY / NOT CANONICAL**. Should delegate to canonical gate or be retired. Not deleted (history preserved).

## System-wide integration status
- **NOT COMPLETE.** Known compute-launching scripts (run_campaign3.py, run_campaign4_dev_pilot.py, campaign4b/c4c runners) are NOT wired through canonical gate.
- Only 4F1 wrapper (`run_experiment_gate.py`) uses 4F1 gate.
- Unknown/uninventoried paths may exist.

## Required for PASS
- Wire canonical gate at shared execution boundary used by all compute/state-changing runners.
- Disable direct runner bypass paths or make them fail closed.
- Add integration tests proving actual runners call gate before compute.
