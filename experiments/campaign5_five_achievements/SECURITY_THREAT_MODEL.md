# Security Threat Model (A5)

**Status:** PARTIAL (internal design + component tests; no independent security verification)

## Protected operations
- Experiment launch / compute execution
- Candidate promotion / generation inheritance
- Research-memory writes / evidence-registry mutation
- Experiment-state transitions
- Sealed holdout access

## Threats (must be tested)
Direct execution, imported callable functions, internal invocation, dynamic imports, subprocess/child processes, parallel workers, CI/scheduled jobs, state mutation, authorization replay, concurrent execution, credential/key compromise, evidence modification, ledger/manifest tampering, recovery/restart behavior, privilege boundaries.

## Current controls (evidenced)
- HMAC auth gate (component) 9/9 tests PASS.
- Fail-closed default for all modes (4F.6). 
- Entrypoint guard integrated in 8/23 known runners (syntax-ok); runtime block proof for run_rsix.py + run_campaign4_dev_pilot.py.
- SHA-256 manifests / tamper test for v2 bundle.

## Known gaps (honest)
- Universal enforcement NOT ESTABLISHED (~15 known unprotected paths; 0 disabled fail-closed; unknown paths possible).
- No operation-level auth inside imported functions/state transitions.
- No atomic durable authorization consumption / replay ledger.
- No operational external key custody or independent approval.
- No OS/process isolation.
- No unaffiliated security review.

## Required guarantee
NO AUTHORIZATION → NO EXECUTION (and no protected state mutation) — only established where runtime-tested.
