# Stage 10.3 Report (Partial)

Baseline: d68ecbd. Date: 2026-12-20.

## Fix
- Added per-artifact manifest (EXPECTED/COMMITTED) in grant ledger; generation commit registers manifest then marks each artifact committed.

## Fresh governed run (temp, non-scientific)
- max_operations=4, max_generations=5.
- Consumptions: prereg(-1), G0(0), G1(1), G2(2). G3 blocked fail-closed.
- Manifest: G0=6 COMMITTED, G1=13 COMMITTED, G2=13 COMMITTED. No G3 entries.

## Limitations
- Post-run batch writes still coarse.
- 4F.14 unresolved.
- No restart/concurrency/self-expansion suite.
