# RSI-X v2 Evolution (evidence-driven self-mod) — local run

**Date (local):** 2026-12-20
**Scope:** RSI-X runnable harness (stdlib-only). Constructed synthetic tasks. NOT AGI. NOT full RSI.
**Baseline:** `/root/RSI-X` (sealed G0-G5 proof package, verifier 65/65 PASS).

## Highest-impact unresolved limitation targeted
Baseline second-order claim was inconclusive: G5-vs-G0 policy-yield delta +0.0098, 95% CI [-0.0309, 0.0500] (n=10 meta-episodes), and the code itself documented selection noise (`use_all_seeds=False` preserves legacy; campaign 3+ should pass `use_all_seeds=True`). Policy self-mod was blind random mutation not using phase-A run evidence.

## Changes (real code, auditable)
1. `improver/self_modification/self_modify.py`: evidence-driven policy mutation (uses selector stats, accept rate, per-domain weakness; adds evidence-driven best-guess candidate). 
2. `run_rsix.py`: phase-B meta-evaluation uses `use_all_seeds=True` and 5 dev/hold episodes (was 3, 1-seed); passes phase-A evidence into mutation.
3. `run_rsix.py`: final second-order test uses 20 paired episodes with `use_all_seeds=True` (was 10, 1-seed).
4. `run_rsix.py`: added genuine cross-family transfer (SCHED/ROUTE, different task structure) via existing `make_transfer_task_suite` (was unused in main run) alongside budget-shift transfer.
5. `run_rsix.py`: fixed fresh-outdir provenance bug (mkdir inventions/candidates/validated).

## Results (same salt `rsix_v1`, same seeds/suite structure)
- Main (sealed): G0 0.4584 -> G5 0.5648, delta +0.1064, 95% CI [+0.0296, +0.1833], one-sided p=0.0. **SUPPORTED (synthetic scope).**
- Second-order (higher power): G0 policy yield 0.1492, G5 policy yield 0.1842, delta +0.0350, 95% CI [-0.0040, +0.0738], p_one_sided=0.04, n=20, use_all_seeds=true. **INCONCLUSIVE at 95% CI (borderline; lower bound just below 0).** Improved over v1 (+0.0098, CI [-0.0309,0.0500]) but not a clean claim.
- Transfer (budget-shift): G5-G0 +0.2339, random control 0.4999. G5 beats random.
- Transfer (cross-family SCHED/ROUTE, new): G5-G0 +0.2443, random control 0.5638. G5 beats random on different task family.
- Policy self-mod adopted at G3 and G4 (evidence-driven); mechanism adopted at G1 only; no regressions.

## Verification
- `python3 verification/offline_verifier.py --root .` => PASS (65 checks, 0 errors)
- `python3 verification/tamper_tests/tamper_test.py --root .` => PASS (summary/lineage/missing-invention tamper detected)
- SHA256SUMS regenerated for bundle.

## Limits (honest)
- Synthetic constructed tasks only; small scale; no external replication.
- Second-order claim NOT established at 95% CI (borderline).
- Mechanism improvement plateaued after G1; policy changes did not yield further sealed-mechanism gains in this run.
- No AGI/full-RSI claim.

## Reproduce
```bash
cd /tmp/opencode/rsix_v2_work
python3 run_rsix.py run --out /tmp/opencode/rsix_v2_run
# then assemble bundle / verify as done in this session
python3 verification/offline_verifier.py --root /tmp/opencode/rsix_v2_bundle
python3 verification/tamper_tests/tamper_test.py --root /tmp/opencode/rsix_v2_bundle
```
