# Stage 20 preregistration

Stage 19 ended as design work without a freeze; its history is in `../stage_19/`. File names ending in 19 were kept.

**Status: DRAFT until the commit named "stage20: PROTOCOL FREEZE".** The machine-readable part is `prereg.json`; if the two disagree, `prereg.json` decides. Amendments after the freeze go in `AMENDMENTS.md` with a time and reason; nothing here is edited.

Question: can CAIN-42's improver improve itself, so that the improved improver (1) beats the original on unseen task families, (2) beats spending the same compute without improving the improver, and (3) makes the *next* improvements better than a never-changing improver would?

**Scope:** bandit tasks with **fading feedback**: each time an option is used, the reward the solver *sees* from it becomes rarer (factor scale per use), but the option's true quality, which the score uses, does not change. A good solver must learn that falling rewards are misleading here. Earlier texts called this "wearing arms scored on mean reward", which is wrong: nothing that is scored wears out, and the score is mean true quality. All arms of the experiment meet the same tasks, so comparisons are fair, but every claim from P1–P3 is about this unusual task. A version in which the score wears too was not tested. It is one type picked from 11 by a screen that ran only G0. G0 is weak on this type: a hand-set improver already gains about +0.018. A large P1 therefore shows room for improvement, not recursion, so C is always reported next to the hand-tuned improver H.

## A. Engine
`src/rsi19.c` v7, SHA-256 in `grant.json`. Earlier versions and their hashes: `engineering/engine_history/`.
## B. Build
gcc, `-O3 -std=gnu11 -march=native -ffp-contract=off -fno-math-errno`. Results are bit-identical for AVX-512, AVX2 and SSE2 builds, 1 to 16 threads and -O0 (`engineering/results/`). Not tested on non-x86 or physically older hardware.
## C. Second implementations
`independent/indep19.py` (same session) and `independent/second_validation/scorer.c` (other session, blind, from SPEC.md) reproduce scoring. The *search* has no second implementation; it is reproduced by re-running the engine. All of this is internal: same AI model, same user.
## D. Qualification
Engineering 42/42, statistics: `statistics_audit/results/`. Every failure met on the way, including unresolved ones: `engineering/FAILURES.md`.
## E. Separation of development and final data
Search sees only the 24 development families, all of one problem type: bandits with fading feedback, scored on the mean true quality of all pulls (see Scope). It was the only one of 11 screened types with room for improvement (`development/HEADROOM_RULE.md`). **Claims from P1–P3 are limited to this problem type.** Final families are generated from a key that does not exist until after training is committed and pushed. Pilot and design work used a throw-away key.
## F. Dataset and beacon
key = SHA-256(drand randomness of round N ‖ SHA-256(prereg.json)). Beacon: drand default chain `8990e7a9aaed2ffed73dbd7092123d6f289930540d7651336225dc172e51b2ce`, genesis 1595431050, one round every 30 s; at least 2 relays must agree, SHA-256(signature) must equal the randomness, and the BLS signature is checked. N is written to `FINAL_ROUND.json`, committed and pushed at least 300 s before round N is published. Generator: `src/families19.py`. Strata, 16 families each: T1 same ranges, T2 larger, T3 shifted horizon (these three are the primary strata), T4 other reward structures (four variants; two were screened and dropped, two were never screened), T5 different problems (bin packing, job dispatch). T4 and T5 test transfer only.
## G. Compute and measurement
One lineage = 3,296 solver runs (`development/BUDGET_RULE.md`). Per replicate, the training runs below get the same budget T, counted in lineages of 3,296 + 800 runs; about 16 cycles at G0's settings. Arms may complete different numbers of cycles within T because a controller can make a cycle cheaper or dearer. That is part of the treatment; cycles and unused budget are reported.

| Training run | Who controls the search for the next improver |
|---|---|
| SELF → arm C | the current improver itself |
| FROZEN → arm E | G0, forever. The controller genome is the only difference from SELF; seeds are the same |
| TUNED → arm FT | a fixed controller set by hand by the author: gate 1.0, stages 12/32/100. One untested choice, no search was spent on it |
| DRIFT → arm FD | G0 plus as many random unselected edits as SELF adopted |
| TRANS_SELF, TRANS_G0 → arms TS, T0 | transplant test: a new search from G0 with fresh seeds, controlled by SELF's final improver or by G0 |
| TRANS_MID → arm TM | the same transplant search, controlled by SELF's halfway improver |
| NEXT_SELF, NEXT_MID, NEXT_G0 → arms N8, N4, N0 | next-improver test: a new search that **starts from SELF's halfway improver**, not from G0, with its own fresh seeds, controlled by SELF's final improver, its halfway improver, or G0 |
| noCross, noDouble, noLearn, noInherit, noLibrary, noFilter, noLineage, noneOfFour → arms M-… | SELF with one mechanism (or the first four) switched off for the whole search; same seeds as SELF. Run in the first `mechanism_replicates` replicates only |
| NONMETA → arm B | none: all compute goes to ordinary solver search |

What the controller sets: stage sizes, gate, promotion rule, the shares of recombined and two-part edits, step size and rate of edits, weights over the six limitation hypotheses. The last eight genes are not scored directly. Each child is built with its own values of them, so values that make good edits are inherited with those edits (indirect selection). That a gene value good for solver search is also good for improver search is an untested assumption. SELF and FROZEN both learn hypothesis weights, so no claim is made about those weights.
Improvers are compared at 3,296 runs per lineage; P1 and P3 are repeated at 13,184 runs as a named secondary check. "Matched" always means **solver runs**; node operations differ between arms and are reported next to every primary result, with a descriptive adjusted effect: difference minus (gain per doubling of operations, measured by D2 − A) × log2(operations ratio). It does not enter any verdict. Gain = true score of the final solver minus true score of the default start solver, each over 2,000 fresh runs.
Reported separately for each intervention: capability, compute, runtime, numerical fidelity, regression rate, transfer.
## H. Hypotheses, criteria, statistics
| Test | Contrast | Claim if supported |
|---|---|---|
| P1 | C − A | the self-improved improver beats the original at equal deployment compute |
| P2 | C − B | it also beats spending the same total compute on ordinary search |
| C − H | C − H | it also beats an improver with settings fixed by hand (by a Claude session, from tests on the old families) |
| C − H2 | C − H2 | the same for H2, which is H with its validation sample trimmed until two generations fit the budget. H costs 1,660 runs per generation, 12 too many, so it gets one generation and leaves half its budget unused. Found in the final audit before the freeze; beating H alone would have been too easy. **Wherever this protocol requires C − H, it also requires C − H2** |
| C − H3 | C − H3 | the same for H3: G0 tuned on the current development families with at most 13,104 lineages, no more than one training arm, by ordinary one-at-a-time tuning and combination (`development/H3_RULE.md`). H and H2 were set on older families, so without H3 CAIN would have had the only tuned access to these families. H, H2 and H3 were all prepared by an AI session, not by a human expert |
| P3 | C − E | an improver that controls its own improvement ends better than one improved under fixed control: **the second-order test**. The effect must also be at least 4% of G0's mean gain |

### Editor advantage (the central measurement)
Target and improver are separate. At level 1 the target is a **solver** and the improver is a genome that searches for better solvers. At level 2 the target is an **improver genome** and the improver is the genome that controls the search for better genomes.

Editor advantage = gain produced by the later improver minus gain produced by the earlier improver, on identical targets, seeds and budgets. Unit, interval, p-value and 0.0035 minimum as for the other contrasts.

| Level | Midpoint against G0 | Final against midpoint | Identical for both sides |
|---|---|---|---|
| 1: improving solvers | S4 − G0, implied by `QUARTER 1` and `QUARTER 2`, reported as `G4-G0` | `LATE` | two start solvers, held-out families, lineage seeds, 3,296 runs |
| 2a: improving G0 | `TM-T0` | `TS-TM` | start genome G0, development families, search seeds, budget T. The resulting improvers are then compared on held-out families |
| 2b: improving an already evolved improver | `N4-N0` | `N8-N4` | the same, but the start genome is SELF's halfway improver |

Level 2 is the second-order claim. Success at level 1 cannot replace it. Level 2b is the nearest test of the owner's question "is G2 better at making G3 than G1 was at making G2": the target is an evolved improver and only the maker differs. All four level 2 tests form one Holm family and all four are required for a repeated cycle and for compounding. Limits: two starting targets; the halfway improver is both target and controller in N4; level 2b was added after the pilot started, so its variance and power are **unknown**. If one of these tests fails, the effect is "not established"; that is not evidence of no effect. H3 is tuned once and shared by all replicates, so C − H3 says nothing about how much a repeated tuning would vary. Every added required test lowers the chance of an overall pass even when all effects are real; the joint power is reported next to the verdict.
Each replicate is a complete rerun of the loop from its own seeds. All replicates are reported, not the best one.

Method: `STATISTICS.md`. Decision: Holm-adjusted p < 0.05 within the family of tests, 99% CI above 0, and effect at least 0.0035 (far stratum: 0.1 SD of G0 lineage gains). Why 0.0035: it was about 4% of G0's mean gain on the first development families (0.088) and half of what four times the search compute bought there (+0.0073, `docs/BOTTLENECKS.md`). It was fixed before the change of families and is not lowered. It is a judgement about what is worth having, not a derived constant. A real but smaller effect is labelled so. All contrasts and test families: `prereg.json`. Unit of analysis: replicate × family. The number of replicates comes from `development/REPLICATE_RULE.md`; its result is in `development/power.json`.
Verdicts are computed by `closure19.py`; nobody chooses them afterwards. The rules:

| Verdict | SUPPORTED needs |
|---|---|
| First-order improvement | 99% CI of G0's mean gain on T1–T3 above 0, A/A control quiet |
| Improver improvement | P1, P2, C − H, C − H2 and C − H3, A/A control quiet |
| Held-out performance | P1, A/A control quiet |
| Invention | `ABL library` and `ABL scrambled`, and a motif that counts under `docs/NOVELTY_SPEC.md` (v3) in both implementations of that rule, in at least half of the final improvers |
| Causal attribution | at least one edit-group removal, and `ABL scrambled` at least significant |
| Generalization | T2, T3 and T4 (C − A) |
| Transfer | T5 (C − A) |
| Functional inheritance | at least one edit-group removal, and at least one later generation better than its parent |
| Second-order improvement | P1, P2, C − H, C − H2, C − H3 and P3, the 4% minimum, and C better than FD. There is no partial label |
| Scope of a second-order pass | "beats a hand-set fixed improver" only if C − FT is supported; otherwise "tuned itself past its own starting point, not past a hand-set fixed improver" |
| Repeated cycle | `LATE` (final against halfway), at least one later generation better than its parent, and the four level 2 tests `TM-T0`, `TS-TM`, `N4-N0`, `N8-N4`: put in charge of a fresh search, the halfway improver must yield a better improver than G0 does, and the final one a better improver than the halfway one |
| Sustained compounding | P1, P2, C − H, C − H2, C − H3, the four level 2 tests, and each of the four quarters of the search budget adds a supported gain. A jump followed by a plateau fails. Definition: a quarter is T/4 = 3,300 lineages of one SELF search. Snapshot i is the improver in use at the end of the cycle that brings use nearest to i·T/8; the quarters compare S2 − G0, S4 − S2, S6 − S4 and C − S6. Metric: mean gain at 3,296 solver runs per lineage on the held-out families of T1–T3, the same families and seeds for all snapshots. Minimum effect 0.0035 for each quarter; 99% interval and p from the crossed test with replicates and families as random factors; Holm over the four quarters. All four are needed, so Holm makes the joint claim stricter than necessary, not looser |
| A mechanism contributed | its `MECH` test (SELF minus the same search without it). Without support, no causal claim is made for it |

**INTERNAL CRITERIA MET** (never "closed": external replication is outside this campaign) needs all ten transitions defined below, plus recalculation, re-execution and integrity. **PARTIALLY CLOSED** needs those three plus transitions 3, 4, 6 and 8. Everything else is **NOT CLOSED**. `matrix20.py` turns the result into VERIFIED, PARTIAL, FAILED, OPEN or NOT TESTABLE per criterion, with no manual entry. Its headline, *full closure*, also needs C − FT, the 4% rule and an **independent external replication**. Nothing inside this project can supply that last item, so the best result this campaign can reach is "INTERNAL CRITERIA MET, AWAITING EXTERNAL REPLICATION". The transplant test and the 13,184-run check cannot rescue a failed P3.
"At least one later generation better than its parent" counts a significant gain of any size, also one below the smallest effect of interest. G0's own 99% CI is a one-sample t interval over family means. Every row is re-scored by the blind scorer; one mismatch fails recalculation.
A null P3 is "not established", and is called evidence of no effect only if its 95% CI excludes the smallest effect of interest.
Stopping rule: fixed sample. No interim looks, no added replicates. A crashed replicate is rerun from its seed only if its ledger is incomplete; the failed ledger is kept as `failed_*`. Every start and end of a run is appended to `attempts.jsonl` before any work; a start without an end and without its kept ledger, or a second completed attempt, fails integrity. A failed ledger must have a header and an unbroken chain and must not be a finished run. The log's hash is part of the pushed announcement of the final round.
**Training seeds** come from a drand round whose number is written in `prereg.json` (`train_round`) before it exists: salt = SHA-256(random value, SHA-256 of `prereg.json`). The frozen commit is pushed before that round. Both random values are accepted only with a valid drand threshold signature (`check_bls`); without that check the protocol counts as not followed. So nobody can choose a lucky salt, and repeating a run gives the same ledger. Limit: no local log can prove that no other run was ever made elsewhere; what the public record shows is that this freeze was the only one and that its seeds were not chosen.
Accounting: `checks19.py` fails integrity if any lineage exceeds its registered solver runs or any training run exceeds T. All arms meet the same families and lineage seeds (AA uses its own seeds on purpose); the blind scorer checks this row by row. Unused budget counts as part of the arm and is reported. A family, arm, replicate or lineage is never excluded; a missing one stops the analysis or makes the contrast NOT EVALUABLE.
Also reported, without influence on verdicts: leave-one-replicate-out range, sum of single removals against the total effect (interaction), the same for the four search mechanisms (`MECH noneOfFour` against the four single ones), the share of the total advantage lost with each removed edit group (its interval is the contrast's interval divided by the estimated advantage), which ablated genomes had to be shrunk, cycles, adopted and rejected candidates and unused budget per training run, CPU and wall time, memory, solver runs, node operations, completed generations and lineages with zero generations for every arm. Tail report for P1–P3: per-replicate and per-family differences and the 95% limit on the share of harmful replicates. The test cannot detect rare large losses (`STATISTICS.md`, Limits).
### Definitions (added after a code-blind reader listed what this text did not decide; always the stricter reading)
* **Transitions.** 1 limitation recorded before every cycle, in all replicates. 2 invention. 3 test: protocol followed, A/A quiet, statistics QUALIFIED. 4 validated improvement = improver improvement. 5 transfer = generalization and transfer. 6 functional inheritance. 7 P2. 8 second-order improvement. 9 repeated cycle. 10 sustained compounding. PARTIALLY CLOSED needs 3, 4, 6 and 8.
* **Protocol followed:** every ledger carries the hash of `prereg.json`, all replicates are present, training files equal the announced hashes, both drand signatures verify.
* **Recalculation:** the blind scorer re-scores every row with zero mismatches, **and** the first independent implementation re-scores at least `min_rescored` = 600 rows and recomputes every contrast and decision with zero mismatches. The 600 are an additional check, not a substitute for "every row".
* **Re-execution:** one training replicate, chosen by the final random value (key mod R), and the first two families of every stratum with all arms are run again from seeds; every record must be identical (`reproduce19.py required`, `collect`).
* **Integrity:** rows hash equals the ledger's; training files equal the announcement; no lineage above its budget and no training run above T; accounting complete and positive; attempt log complete and equal to the announced hash; training salt derived from the frozen beacon round.
* **Significant, of any size:** Holm-adjusted p < 0.05 and 99% CI above 0. **SUPPORTED, supported, better than, beats:** also at least the smallest effect. "At least significant" means the first, everything else the second. C − FD must be SUPPORTED.
* **Contrasts in no test family** are descriptive and can never carry a verdict.
* **Far stratum unit:** SD of the individual gains of all lineages of arm A, pooled over the families of the same problem class in that stratum, with divisor N.
* **Later generation:** G2 − G1 to G8 − G7. G1 − G0 does not count. Where no replicate adopted anything the difference is 0 and cannot pass.
* **A/A control:** two-sided 99% CI of AA − A contains 0. If it does not, or is missing, **no** positive verdict is issued for any contrast.
* **Edit-group removal:** the six groups proposal, vocab, alloc, gate, rule, library, each SUPPORTED; the scrambled library is a control, not a removal.
* **Invention flag:** the same motif must count in both implementations; the replicates with such a motif must be at least half of all, so rounded up when R is odd. No tolerance near 0.95.
* **Missing data:** a cell with some but not all lineages, a duplicate, a wrong label or a wrong number of families stops the analysis: no verdict exists. A whole missing cell makes every contrast that uses it NOT EVALUABLE.
* **4% rule:** point estimate of P3 against 4% of the mean gain of arm A, both over T1–T3 at 3,296 runs.
* **Evidence of no effect for P3:** upper end of the 95% CI below 0.0035.
* **Snapshot i:** taken at the end of the first cycle at which use is at least i·T/8 minus half that cycle's cost. G0 is never a snapshot unless no cycle was completed. The last snapshot is always the last adopted improver.
* **Partial labels:** they carry no weight in transitions. Partial means: improver improvement, held-out: P1 significant; invention: library or rule removal significant; causal attribution and inheritance: one removal significant; generalization: one of T2 to T4 significant; transfer: T5 significant; repeated cycle: `LATE` significant or one later generation better than its parent. Second order and compounding have none.
* **Matrix words:** VERIFIED = every named condition passed; PARTIAL = some passed, or significant below the smallest effect; FAILED = evaluated and not met; OPEN = not evaluated; NOT TESTABLE = outside the design. In the owner's words: PASS, PARTIAL, FAIL, NOT TESTED, BLOCKED. "NOT ESTABLISHED" is the public status of second-order RSI, AGI and external replication, whatever the matrix says.
* **Rows:** one JSON object per family, then lists `[arm, replicate or null, family, lineage, gain, solver runs, node operations, edits retained, generations, final program, seed]`; replicates count from 0; the gain is rounded to 10 decimals.
* **Arms that are easily misread.** B: G0 at normal budget, but each lineage starts from the solver that NONMETA found with the whole training budget T; gain is always measured from the default start solver. CB: the same start with improver C. D2, D4, D8: G0 with 2, 4, 8 times the runs per lineage. Cx4, Ex4: C and E with 4 times the runs. RANDOM: G0 with every proposal drawn fresh, so no parent is used. PLACEBO: G0 plus as many random unselected edits as SELF adopted, with motifs from SELF's pool. C-group: C with the genes of that edit group put back to G0's values. C-scrambled: C with every library motif replaced by a random one of the same size. Conly-library: G0 plus C's library only.
* **Dependence:** contrasts inside a replicate share runs. N4 uses the halfway improver as target and as controller, so `N4-N0` and `N8-N4` share noise with S4. Holm remains valid under dependence.
## I. Selection and rejection
Inside training each cycle screens, refines and gates candidates on fresh development lineages and adopts at most one (`src/meta19.py`). The final improver is the last adopted one; there is no choice among replicates or snapshots. If a replicate adopts nothing, its C equals A and it stays in. A segment in which no replicate adopted anything gives a difference of exactly 0, so it can never pass as a better generation; no separate adoption rule is needed. All rejected candidates stay in the ledgers. No arm, replicate or family may be dropped.
## J. Controls and ablations
AA (A/A null), H, H2, H3 (tuned fixed settings), RANDOM (no selection of parents), PLACEBO (same number of unselected edits, used as improver), hand-set and drifting controllers (FT, FD), transplant (TS, T0), D2/D4/D8 (more compute, original improver), NONMETA (B, CB), snapshots S1–S7, removal of each of six edit groups, motifs replaced by random ones of equal size, library only.
If undoing an edit group leaves a genome whose generations do not fit the lineage budget evenly, the three sample sizes are shrunk by a common factor until the nearest whole number of generations fits the budget (`revert` in `src/eval19.py`). Otherwise an ablated genome slightly over half the budget would lose a whole generation, as baseline H did, and the test would measure lost budget. The factor is reported; the arm is never dropped. Known limits of the ablations: they change the finished improver; they do not replay history. If the A/A control is significant at 99%, no positive verdict is issued.
## K. Reproduction
`REPRODUCE.md`.
## L. Authorization and evidence boundaries
Runs need `grant.json`: Ed25519-signed, expiring, phase-limited, compute-limited and bound to file hashes. The key belongs to the project, so this proves order and integrity, **not** independent approval. This stage may not change main, other branches, other repositories or the public status lines. Whatever happens, these stay: AGI: NOT ESTABLISHED. RSI: EXPERIMENTAL. LEVEL E: NOT ESTABLISHED. SECOND-ORDER RSI: NOT ESTABLISHED, which here means without independent external replication. INDEPENDENT EXTERNAL REPLICATION: NOT ESTABLISHED.
Invention classes and the motif novelty rule: `docs/INVENTION_REGISTRY.md`, `novelty19.py`.
The owner's criteria mapped to tests: `docs/CRITERIA.md`. What was already known when this was frozen: `docs/EXPOSURE.md`.
