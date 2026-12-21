# Stage 14 diagnostic analysis plan (EXPLORATORY; written before the full diagnostic results)

Written 2026-12-21, before replicates 3–7 of the truth-scored replay and before the 32-replicate library counterfactual finished.

**Already seen when this was written** (disclosed):

- the records-only statistics in `D14A_RECORDS.json`;
- partial replay summaries for replicates 0–2 (104 generations, used only to test the analysis script);
- the replicate-0 run of the library counterfactual (harness check).

These are diagnostics on Stage 13 data that has already been seen. **They are not confirmatory evidence.** Their only purpose is to decide what the preregistered Stage 14 experiment must test.

## Central question

Why does retention collapse after the first successful cycle (retain rate 0.58 with no prior retain, 0.063 after one, published records)? And can an inherited library overcome the collapse without inheriting the adaptive process?

## Decomposition (fixed before the results)

For each generation, split by phase (before / after the lineage's first retain):

P(retain) = P(a real-gain candidate exists among the K proposed) × P(it reaches the gate | exists) × P(gate retains it | reaches) + P(false retain).

"Real gain" means a gain on the independent truth suite (400 paired runs) greater than δ = 0.02. Sensitivity is reported at δ ∈ {0, 0.01, 0.03}.

## Competing explanations and the statistic that discriminates them

| # | Explanation | Discriminating statistic | Counts as supported (exploratory) if |
|---|---|---|---|
| E1 | **Exhaustion:** few real improvements remain near the new incumbent | P(any candidate truth gain > δ), and the max truth gain per generation, after vs before | P(exists) after the first retain is less than half of P(exists) before, and this factor accounts for most of the drop |
| E2 | **Gate power:** real improvements reach the gate but are rejected | P(gate retains a real-gain finalist), after vs before; finalist recall | Recall after < 0.5, and this factor accounts for most of the drop |
| E3 | **Search ranking:** real improvements are proposed but screening and refinement do not promote them | P(a real-gain candidate becomes a finalist \| exists), after vs before | < 0.5 after, and this factor accounts for most of the drop |
| E4 | **False early retains:** the "before" rate is inflated by false positives | Precision of retains (truth gain > 0) before vs after; retain rate in null-like generations (no candidate with positive truth gain) | Precision before < 0.8, or null-like retain rate ≥ 0.05 |
| E5 | **Candidate-distribution shift:** the generator changes after a retain | Share of library operators, screen-identical duplicates, pads, clone-rejection rate | Descriptive; can explain an E1 effect, never replace it |
| E6 | **Clone rejection as an exhaustion signal** | Within-generation-index correlation between clone rate and max truth gain (controls for the generation-0 confound) | Consistent negative correlation in both phases |

Several explanations can hold at once. Each factor's contribution is reported as the ratio of after to before.

## Library question (counterfactual `cf14_library.py`)

All variants use Stage 13 condition C's frozen process, its RNG tag and its paired suites. Only the starting library content differs:

- C_REPRO: the validated library (must reproduce the published hashes);
- C_SCR: matched-size scrambled library;
- C_EMPTY: no library.

Outcomes are retains confirmed on an independent suite, and confirmed second-or-later cycles.

| Hypothesis | Pattern |
|---|---|
| L1: validated content helps | C_REPRO > C_SCR, and C_REPRO > C_EMPTY |
| L2: any library helps (embedding or operator availability, not knowledge) | C_REPRO ≈ C_SCR > C_EMPTY |
| L3: no library effect | all three ≈ equal |

Paired bootstrap 95% CIs are reported. With n = 32, a difference smaller than about 0.3 cycles per lineage cannot be resolved; an inconclusive result is reported as inconclusive.

## Known limitations

- Truth gains are noisy estimates. The maximum of 24 noisy gains is biased upward, equally in both phases, so the comparison between phases stays valid.
- "Screen-identical" means identical on 24 discrete-outcome runs and may include coincidences. "Truth-identical" (400 runs) is the stricter measure.
- The replay covers the 8 replicates (0–7) that the CPU budget allows. Replicates 8–31 are not replayed, and nothing measured on 0–7 is extrapolated without saying so.
