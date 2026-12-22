# Rule for the third fixed baseline, H3 (written 2026-12-22, before `tune_h3.py` was run)

**Reason.** H was put together by a Claude session at 12:32 UTC from one-factor tests on the old development families at 13,184 runs per lineage. It was never tuned on the current families, while CAIN trains on them with T = 13,200 lineages. H2 repairs H's budget, not this difference in task exposure.

**Procedure.** Ordinary parameter tuning, one setting at a time, then combinations. No library, no evolved genome, nothing taken from a pilot.
1. Candidates: the 13 single changes of the original diagnostic script (`FACTORS` in `tune_h3.py`), unchanged.
2. Round 1: G0 and the 13 changes on the 24 current development families, 24 lineages per family each, same seeds for all, 3,296 runs per lineage: 8,064 lineages.
3. Rank by mean gain over G0. Build nested combinations of the best 1, 2, 3, 4, 5 changes with a positive mean, skipping a change that sets a parameter already set by a better one.
4. Round 2, fresh seeds: G0, H2 and the combinations, 30 lineages per family each: at most 5,040 lineages.
5. H3 is the highest mean of round 2. If that is G0 or H2, H3 equals it and this is reported.
6. Every candidate's validation sample is trimmed until its nearest whole number of generations fits the budget, so none wastes compute.

**Accounting.** At most 13,104 lineages, below the 13,200 of each training arm. Same families, same budget per lineage, same engine. One H3 for all replicates, tuned once, whatever the result. The script refuses to run a second time.

**Honest name.** H, H2 and H3 are baselines **set by hand or by ordinary tuning, prepared by an AI session**. No human expert designed them. An outside expert's baseline is still missing and is invited in `external_replication/README.md`.
