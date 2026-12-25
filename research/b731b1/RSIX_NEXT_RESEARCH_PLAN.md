# RSIX next research plan (session b731b1)

Order follows the bottleneck map. Every step is preregistered before seeds exist, and code is pushed first.

1. **SO2 (running):** do the adopted policies (G5, G9) beat the frozen G0 policy on validated yield at equal discovery compute? Controls: random edit, 2× compute. N = 2000, drand round 6740310. Preregistration in `so2/PREREGISTRATION.md`.
2. **SO3: validated-objective self-modification.**
   - Replace `improvement` with validated yield (held-out tasks and seeds) in policy selection and adoption.
   - Replace the 3 + 3 strict `>` with a sequential paired test.
   - Run K independent lineages (for example 16 × G1–G6) of: original rule vs corrected rule vs frozen G0 vs random-edit lineage, at equal total compute (the extra evaluation cost of the corrected rule is charged).
   - Primary metric: validated yield of the final policy on confirmation episodes. This tests whether a better *evaluation method* makes the improver better at improving itself (second order, with compounding measured across generations).
3. **SO4: beyond templates.** A typed program space for arm-selection mechanisms: primitive statistics (counts, means, variances, confidence bounds), index expressions and elimination schedules, under a size limit.
   - Synthesis by enumeration plus mutation; sandbox (no imports, no I/O, op budget).
   - Novelty measured as behavioural distance from all 6 templates on a probe set; usefulness measured separately on validated quality.
   - Test for hidden template dependence by ablating template-derived primitives.
4. **SO5: transfer.** Task families from a different generator (structured bandits, with a non-Bernoulli reward model and a different budget regime), selected and confirmed on disjoint splits. "Synthetic transfer" is labelled as such.
5. **Integrity:** per-generation immutable code snapshots (git commit per generation) so lineages can be re-executed.

Status does not change unless a preregistered criterion is met. AGI: NOT ESTABLISHED. RSI: EXPERIMENTAL. FULL RSI: NOT ESTABLISHED.
