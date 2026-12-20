# Campaign 4F.3 Report (partial, honest)

## What was done
- Added shared application-level boundary `experiments/campaign4f3/execution_boundary.py` using canonical 4F.1 HMAC gate.
- Integrated fail-closed guard into `run_rsix.py` (real runner entrypoint). Confirmatory/protected modes now blocked before execution.
- Evidence: `python3 run_rsix.py run --out /tmp/should_not_run --execution-mode confirmatory --experiment-id rsix-main` => `{"ok": false, "error": "protected_mode_requires_prereg_and_config_hash_binding"}` (no run started).

## What is NOT done
- Only 1 real runner integrated (`run_rsix.py`) + gate demo; other 23 inventoried paths remain unprotected (run_campaign2/3, campaign4 dev pilots, campaign4b/4c scripts etc.).
- No OS/infrastructure isolation; application-level guard only.
- Trusted key custody/external IAM not operational (BLOCKED).
- No direct/subprocess/shell bypass suite across all paths.
- No promotion/inheritance runner integration.

## Status
No scientific computation run. No historical evidence changed. No promotion. AGI NOT ESTABLISHED. RSI EXPERIMENTAL. INDEPENDENT EXTERNAL REPLICATION: 0.
