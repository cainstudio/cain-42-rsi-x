# PGATE-1 Confirmatory Preregistration (DRAFT — NOT FROZEN)

**Status:** DRAFT. Not preregistered. Do not run confirmatory analysis before freezing code+config+seeds and committing hashes.

## Hypothesis
A cost-aware promotion gate (LIB_COSTGATE: probe-solve NI + probe-ops cost + retroactive pruning) improves over MATCHED_COST (same total compute, no library) on held-out motif tasks at depth>=4, while not harming structural/unseen transfer tasks, at comparable compute.

## Baseline / predecessor
- LIB-1 (d5005f4): INHERITANCE_SPECIFIC_BUT_COMPUTE_EXPLAINED; negative transfer; H1 not supported.
- pgate1 pilot (seeds 1001-1010, n=10, dev-only): all tol variants REJECTED by promotion_gate_v2.py screen (negative P1, negative unseen transfer, no cache superiority, no verification bundle).

## Arms (from existing pgate1 code)
BASE, MATCHED, LIB_INHERIT, MATCHED_COST, LIB_COSTGATE, COSTGATE_NOPRUNE, LIB_GREEDY, CACHE_COST.

## Primary/guard criteria (must all pass)
- P1 LIB_COSTGATE vs MATCHED_COST (test_motif depth>=4, final gen): superiority mean>=0.05, Holm p<=0.05.
- S1 LIB_COSTGATE vs CACHE_COST (same split): superiority mean>=0.05.
- P4 LIB_COSTGATE vs BASE (structural, NI): LCB95 > -0.05.
- P5 LIB_COSTGATE vs MATCHED_COST (unseen, NI): LCB95 > -0.05.
- Cost ratio (incl invention) <= 1.10.
- Seed coverage >= 32 independent drand-seeded worlds.
- Verifier PASS + tamper-all-detected.
- >=4 byte-identical reruns, 0 different.

## Decision rule
PROMOTE only if all criteria pass via `promotion_gate_v2.py`. Any missing/NaN/failed criterion => REJECT. No aggregate-score-only promotion.

## Deviations to predeclare before freeze
- Seed source/round and derivation command.
- Exact code hash (pgate1.py + lib1.py frozen hash dependency).
- Compute budget / timeout / worker count.
- Any tol selection rule (must be chosen from dev pilot before confirmatory seeds are issued).

## Note
Pilot indicated tol selection risk (all variants negative on P1/P5). Confirmatory run should not proceed unless dev-pilot selection rule yields a candidate with non-negative pilot P1 and acceptable P4; otherwise record as design failure.
