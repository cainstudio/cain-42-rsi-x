# C4F.7B Dynamic Discovery (static, no compute)

Base: c1ee713d5c2778528f9502f102f900d4e193ba6a (campaign4f7a-complete-execution-inventory-2026-12-20)

## Findings
- 8 known runners have callable `main()` (or module-level execution) and **no fail-closed auth guard** on this base branch.
- Because no guard exists, both direct CLI invocation and import-callable `main()` are unguarded. The import-callable bypass is moot but real.
- Dynamic/exec patterns exist in `improver/evaluation_engine/evaluator.py` and `improver/invention_engine/invent.py` (internal candidate evaluation) and in test/verifier scripts.
- CI workflow `.github/workflows/verify.yml` runs verification only (push/PR/workflow_dispatch); does not launch scientific experiments.
- No plugin entrypoint system discovered.

## Limitations
- Static inspection only; no call graph tool run; no compute executed.
- Dynamic paths unresolved where runtime construction is used.
