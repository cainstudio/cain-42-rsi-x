# Stage 19 preregistration

**Status: DRAFT until the commit named "stage19: PROTOCOL FREEZE".** The machine-readable part is `prereg.json`; if the two disagree, `prereg.json` decides. Amendments after the freeze go in `AMENDMENTS.md` with a time and reason; nothing here is edited.

Question: can CAIN-42's improver improve itself, so that the improved improver (1) beats the original on unseen task families, (2) beats spending the same compute without improving the improver, and (3) makes the *next* improvements better than a never-changing improver would?

**Scope:** bandit tasks with wearing arms scored on mean reward, one type picked from 11 by a screen that ran only G0. G0 is weak on this type: a hand-set improver already gains about +0.018. A large P1 therefore shows room for improvement, not recursion, so C is always reported next to the hand-tuned improver H.

## A. Engine
`src/rsi19.c` v7, SHA-256 in `grant.json`. Earlier versions and their hashes: `engineering/engine_history/`.
## B. Build
gcc, `-O3 -std=gnu11 -march=native -ffp-contract=off -fno-math-errno`. Results are bit-identical for AVX-512, AVX2 and SSE2 builds, 1 to 16 threads and -O0 (`engineering/results/`). Not tested on non-x86 or physically older hardware.
## C. Second implementations
`independent/indep19.py` (same session) and `independent/second_validation/scorer.c` (other session, blind, from SPEC.md) reproduce scoring. The *search* has no second implementation; it is reproduced by re-running the engine. All of this is internal: same AI model, same user.
## D. Qualification
Engineering 42/42, statistics: `statistics_audit/results/`. Every failure met on the way, including unresolved ones: `engineering/FAILURES.md`.
## E. Separation of development and final data
Search sees only the 24 development families, all of one problem type: arms that wear out with use, scored on the mean quality of all pulls. It was the only one of 11 screened types with room for improvement (`development/HEADROOM_RULE.md`). **Claims from P1–P3 are limited to this problem type.** Final families are generated from a key that does not exist until after training is committed and pushed. Pilot and design work used a throw-away key.
## F. Dataset and beacon
key = SHA-256(drand randomness of round N ‖ SHA-256(prereg.json)). Beacon: drand default chain `8990e7a9aaed2ffed73dbd7092123d6f289930540d7651336225dc172e51b2ce`, genesis 1595431050, one round every 30 s; at least 2 relays must agree, SHA-256(signature) must equal the randomness, and the BLS signature is checked. N is written to `FINAL_ROUND.json`, committed and pushed at least 300 s before round N is published. Generator: `src/families19.py`. Strata, 16 families each: T1 same ranges, T2 larger, T3 shifted horizon (these three are the primary strata), T4 other reward structures (four variants; two were screened and dropped, two were never screened), T5 different problems (bin packing, job dispatch). T4 and T5 test transfer only.
## G. Compute and measurement
One lineage = 3,296 solver runs (`development/BUDGET_RULE.md`). Per replicate, seven training runs get the same budget T, counted in lineages of 3,296 + 800 runs; about 16 cycles at G0's settings. Arms may complete different numbers of cycles within T because a controller can make a cycle cheaper or dearer. That is part of the treatment; cycles and unused budget are reported.

| Training run | Who controls the search for the next improver |
|---|---|
| SELF → arm C | the current improver itself |
| FROZEN → arm E | G0, forever. The controller genome is the only difference from SELF; seeds are the same |
| TUNED → arm FT | a fixed controller set by hand by the author: gate 1.0, stages 12/32/100. One untested choice, no search was spent on it |
| DRIFT → arm FD | G0 plus as many random unselected edits as SELF adopted |
| TRANS_SELF, TRANS_G0 → arms TS, T0 | transplant test: a new search from G0 with fresh seeds, controlled by SELF's final improver or by G0 |
| NONMETA → arm B | none: all compute goes to ordinary solver search |

What the controller sets: stage sizes, gate, promotion rule, the shares of recombined and two-part edits, step size and rate of edits, weights over the six limitation hypotheses. The last eight genes are not scored directly. Each child is built with its own values of them, so values that make good edits are inherited with those edits (indirect selection). That a gene value good for solver search is also good for improver search is an untested assumption. SELF and FROZEN both learn hypothesis weights, so no claim is made about those weights.
Improvers are compared at 3,296 runs per lineage; P1 and P3 are repeated at 13,184 runs as a named secondary check. "Matched" always means **solver runs**; node operations differ between arms and are reported next to every primary result, with a descriptive adjusted effect: difference minus (gain per doubling of operations, measured by D2 − A) × log2(operations ratio). It does not enter any verdict. Gain = true score of the final solver minus true score of the default start solver, each over 2,000 fresh runs.
Reported separately for each intervention: capability, compute, runtime, numerical fidelity, regression rate, transfer.
## H. Hypotheses, criteria, statistics
| Test | Contrast | Claim if supported |
|---|---|---|
| P1 | C − A | the self-improved improver beats the original at equal deployment compute |
| P2 | C − B | it also beats spending the same total compute on ordinary search |
| C − H | C − H | it also beats the human-tuned improver, the strongest baseline set by hand |
| P3 | C − E | an improver that controls its own improvement ends better than one improved under fixed control: **the second-order test**. The effect must also be at least 4% of G0's mean gain |

Method: `STATISTICS.md`. Decision: Holm-adjusted p < 0.05 within the family of tests, 99% CI above 0, and effect at least 0.0035 (far stratum: 0.1 SD of G0 lineage gains). Why 0.0035: it was about 4% of G0's mean gain on the first development families (0.088) and half of what four times the search compute bought there (+0.0073, `docs/BOTTLENECKS.md`). It was fixed before the change of families and is not lowered. It is a judgement about what is worth having, not a derived constant. A real but smaller effect is labelled so. All contrasts and test families: `prereg.json`. Unit of analysis: replicate × family. The number of replicates comes from `development/REPLICATE_RULE.md`; its result is in `development/power.json`.
Verdicts are computed by `closure19.py`; nobody chooses them afterwards. The rules:

| Verdict | SUPPORTED needs |
|---|---|
| First-order improvement | 99% CI of G0's mean gain on T1–T3 above 0, A/A control quiet |
| Improver improvement | P1 and C − H, A/A control quiet |
| Held-out performance | P1, A/A control quiet |
| Invention | `ABL library` and `ABL scrambled`, and a motif that counts under `docs/NOVELTY_SPEC.md` in at least half of the final improvers |
| Causal attribution | at least one edit-group removal, and `ABL scrambled` at least significant |
| Generalization | T2, T3 and T4 (C − A) |
| Transfer | T5 (C − A) |
| Functional inheritance | at least one edit-group removal, and at least one later generation better than its parent |
| Second-order improvement | P1, P2, C − H and P3, the 4% minimum, and C better than FD. There is no partial label |
| Scope of a second-order pass | "beats a hand-set fixed improver" only if C − FT is supported; otherwise "tuned itself past its own starting point, not past a hand-set fixed improver" |
| Repeated cycle | `LATE` (final against halfway) and at least one later generation better than its parent |

**CLOSED** needs all nine transitions listed in `closure19.py`, plus recalculation, re-execution and integrity. **PARTIALLY CLOSED** needs those three plus test, validated improvement, inheritance and second order. Everything else is **NOT CLOSED**. The transplant test and the 13,184-run check cannot rescue a failed P3.
A null P3 is "not established", and is called evidence of no effect only if its 95% CI excludes the smallest effect of interest.
Stopping rule: fixed sample. No interim looks, no added replicates. A crashed replicate is rerun from its seed only if its ledger is incomplete; the failed ledger is kept.
Also reported, without influence on verdicts: leave-one-replicate-out range, sum of single removals against the total effect (interaction), the share of the total advantage lost with each removed edit group (its interval is the contrast's interval divided by the estimated advantage), which ablated genomes had to be shrunk, cycles, adopted and rejected candidates and unused budget per training run, CPU and wall time, memory, solver runs, node operations, completed generations and lineages with zero generations for every arm. Tail report for P1–P3: per-replicate and per-family differences and the 95% limit on the share of harmful replicates. The test cannot detect rare large losses (`STATISTICS.md`, Limits).
## I. Selection and rejection
Inside training each cycle screens, refines and gates candidates on fresh development lineages and adopts at most one (`src/meta19.py`). The final improver is the last adopted one; there is no choice among replicates or snapshots. If a replicate adopts nothing, its C equals A and it stays in. A snapshot counts as a new generation only if something was adopted in its segment; adoptions per segment are reported. All rejected candidates stay in the ledgers. No arm, replicate or family may be dropped.
## J. Controls and ablations
AA (A/A null), H (human-tuned), RANDOM (no selection of parents), PLACEBO (same number of unselected edits, used as improver), hand-set and drifting controllers (FT, FD), transplant (TS, T0), D2/D4/D8 (more compute, original improver), NONMETA (B, CB), snapshots S1–S7, removal of each of six edit groups, motifs replaced by random ones of equal size, library only.
If undoing an edit group makes one generation cost more than the lineage budget, the three sample sizes are shrunk by a common factor until one generation fits (`revert` in `src/eval19.py`); the arm is never dropped. Known limits of the ablations: they change the finished improver; they do not replay history. If the A/A control is significant at 99%, no positive verdict is issued.
## K. Reproduction
`REPRODUCE.md`.
## L. Authorization and evidence boundaries
Runs need `grant.json`: Ed25519-signed, expiring, phase-limited, compute-limited and bound to file hashes. The key belongs to the project, so this proves order and integrity, **not** independent approval. This stage may not change main, other branches, other repositories or the public status lines. Whatever happens, these stay: AGI: NOT ESTABLISHED. RSI: EXPERIMENTAL. LEVEL E: NOT ESTABLISHED. SECOND-ORDER RSI: NOT SUPPORTED. INDEPENDENT EXTERNAL REPLICATION: NOT ESTABLISHED.
Invention classes and the motif novelty rule: `docs/INVENTION_REGISTRY.md`, `novelty19.py`.
