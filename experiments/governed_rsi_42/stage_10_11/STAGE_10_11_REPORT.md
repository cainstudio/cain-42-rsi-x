# Stage 10.11 Report (Partial)

Baseline: b767850 (Stage 10.10). Date: 2026-12-21.

## Experiment
Real guarded `run_all()` launched in subprocess with finite grant (max_operations=4). External parent waited for barrier signal "READY" (emitted after G0 commit, before G1 loop). Parent verified G0 committed and G1 absent, then SIGKILLed runner. 3 independent repetitions with fresh dirs.

## Results (3/3 PASS)
- G0 committed at barrier: true (all runs)
- G1 present at barrier: false (all runs)
- SIGKILL returncode: -9 (all runs)
- Ledger unchanged after kill: true
- Manifest unchanged after kill: true
- G0 hashes intact: true
- No G1 after kill: true
- Consumptions at barrier/after kill: 2/2 (prereg + G0)

## Limits
- Single boundary (post-G0, pre-G1). No mid-commit interruption, no restart/resume continuation proof.
- 4F.14 unresolved.
- No scientific execution.

## Verdict
**PARTIAL** (this scenario passed).
