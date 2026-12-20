# Campaign 4F.5 Report (PARTIAL / BLOCKED)

## Starting commit
- Base: `83ed563ae72e94b9ab7c2cf9d447f34989bfa5cf` (campaign4f4-universal-enforcement-2026-12-20)
- This branch: `campaign4f5-real-runner-enforcement-2026-12-20`

## Scope
Documentation/audit only in this turn. No scientific experiments, no confirmatory execution, no holdout access, no promotion. No historical scientific evidence modified.

## Results
- Execution paths discovered (known, non-exhaustive): 10 (8 compute runners + 2 gate-level modules).
- Previously known 8 runners resolved: 0.
- Protected runners (real, runtime-enforced): 0.
- Disabled fail-closed: 0.
- Still unprotected known runners: 8.
- Direct-invocation adversarial tests against real runners: 0.
- Adversarial tests passed/failed (gate-level existing): 10/10 boundary, 6/6 controller (prior). No new real-runner integration tests.
- Replay/concurrency: no atomic durable consumption implemented.
- Promotion/inheritance/memory/evidence-registry mutation paths: not runtime-gated.
- Trusted-key custody: BLOCKED (no operational external custody/independent approval).

## Known unprotected runners (mandatory targets)
- run_rsix.py
- run_campaign2.py
- run_campaign3.py
- run_campaign4_dev_pilot.py
- experiments/campaign4b/run_campaign4b_dev.py
- experiments/campaign4b/run_campaign4b_dev_pilot_instrumented.py
- experiments/campaign4c/run_campaign4c_dev.py
- experiments/campaign4b_confirmatory/run_promotion_gate_validation.py

## Blockers
1. Canonical gate not wired into real runners (system-wide bypass remains).
2. No OS/process isolation; subprocess/shell bypass possible.
3. No atomic durable authorization consumption/replay store.
4. No operational external key custody/independent approval.
5. Full execution-path completeness not proven.

## Final status
**PARTIAL / BLOCKED** — no universal enforcement claim.
