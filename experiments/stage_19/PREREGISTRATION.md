# Stage 19 preregistration

**Status: DRAFT until the commit named "stage19: PROTOCOL FREEZE".** The machine-readable part is `prereg.json`; if the two disagree, `prereg.json` decides. Amendments after the freeze go in `AMENDMENTS.md` with a time and reason; nothing here is edited.

Question: can CAIN-42's improver improve itself, so that the improved improver (1) beats the original on unseen task families, (2) beats spending the same compute without improving the improver, and (3) makes the *next* improvements better than a never-changing improver would?

## A. Engine
`src/rsi19.c` v7, SHA-256 in `grant.json`. Earlier versions and their hashes: `engineering/engine_history/`.
## B. Build
gcc, `-O3 -std=gnu11 -march=native -ffp-contract=off -fno-math-errno`. Results are bit-identical for AVX-512, AVX2 and SSE2 builds, 1 to 16 threads and -O0 (`engineering/results/`). Not tested on non-x86 or physically older hardware.
## C. Second implementations
`independent/indep19.py` (same session) and `independent/second_validation/scorer.c` (other session, blind, from SPEC.md) reproduce scoring. The *search* has no second implementation; it is reproduced by re-running the engine. All of this is internal: same AI model, same user.
## D. Qualification
Engineering 42/42, statistics: `statistics_audit/results/`. Every failure met on the way, including unresolved ones: `engineering/FAILURES.md`.
## E. Separation of development and final data
Search sees only the 24 development families. Final families are generated from a key that does not exist until after training is committed and pushed. Pilot and design work used a throw-away key.
## F. Dataset and beacon
key = SHA-256(drand randomness of round N ‖ SHA-256(prereg.json)). Beacon: drand default chain `8990e7a9aaed2ffed73dbd7092123d6f289930540d7651336225dc172e51b2ce`, genesis 1595431050, one round every 30 s; at least 2 relays must agree, SHA-256(signature) must equal the randomness, and the BLS signature is checked. N is written to `FINAL_ROUND.json`, committed and pushed at least 300 s before round N is published. Generator: `src/families19.py`. Strata: T1 near, T2 larger size, T3 shifted budget, T4 different reward structure, T5 different problems (bin packing, job dispatch).
## G. Compute and measurement
One lineage = 13,184 solver runs. Per replicate: SELF, FROZEN and NONMETA each get the same budget T (in lineages of 13,184 + 800 runs). SELF and FROZEN may complete different numbers of cycles within T, because SELF's controller can make a cycle cheaper or dearer (pilot replicate 0: 7 against 8). That is part of the treatment. Cycles and unused budget are reported per arm. Improvers are compared at 13,184 runs per lineage. "Matched" always means **solver runs**; node operations differ between arms and are reported next to every primary result, with a descriptive adjusted effect: difference minus (gain per doubling of operations, measured by D2 − A) × log2(operations ratio). It does not enter any verdict. Gain = true score of the final solver minus true score of the default start solver, each over 2,000 fresh runs.
Reported separately for each intervention: capability, compute, runtime, numerical fidelity, regression rate, transfer.
## H. Hypotheses, criteria, statistics
| Test | Contrast | Claim if supported |
|---|---|---|
| P1 | C − A | the self-improved improver beats the original at equal deployment compute |
| P2 | C − B | it also beats spending the same total compute on ordinary search |
| P3 | C − E | an improver that controls its own improvement ends better than one improved under fixed control: **the second-order test** |

Method: `STATISTICS.md`. Decision: Holm-adjusted p < 0.05 within the family of tests, 99% CI above 0, and effect at least 0.0035 (far stratum: 0.1 SD of G0 lineage gains). Why 0.0035: it is about 4% of G0's mean gain on its own validation lineages in the pilot (0.085), about 0.1 SD of one lineage's gain (SD 0.03), and half of what four times the search compute buys (+0.0073, `docs/BOTTLENECKS.md`). It is a judgement about what is worth having, not a derived constant. A real but smaller effect is labelled so. All contrasts and test families: `prereg.json`. Unit of analysis: replicate × family. The number of replicates comes from `development/REPLICATE_RULE.md`; its result is in `development/power.json`.
Overall verdicts are computed by `closure19.py` from the results; nobody chooses them afterwards. A null P3 is "not established", and is called evidence of no effect only if its 95% CI excludes the smallest effect of interest.
Stopping rule: fixed sample. No interim looks, no added replicates. A crashed replicate is rerun from its seed only if its ledger is incomplete; the failed ledger is kept.
Also reported, without influence on verdicts: leave-one-replicate-out range, sum of single removals against the total effect (interaction), CPU and wall time, memory. Tail report for P1–P3: per-replicate and per-family differences and the 95% limit on the share of harmful replicates. The test cannot detect rare large losses (`STATISTICS.md`, Limits).
## I. Selection and rejection
Inside training each cycle screens, refines and gates candidates on fresh development lineages and adopts at most one (`src/meta19.py`). The final improver is the last adopted one; there is no choice among replicates or snapshots. If a replicate adopts nothing, its C equals A and it stays in. A snapshot counts as a new generation only if something was adopted in its segment; adoptions per segment are reported. All rejected candidates stay in the ledgers. No arm, replicate or family may be dropped.
## J. Controls and ablations
AA (A/A null), H (human-tuned), RANDOM (no selection of parents), PLACEBO (same number of unselected edits), D2/D4/D8 (more compute, original improver), NONMETA (B, CB), snapshots S1–S7, removal of each of six edit groups, motifs replaced by random ones of equal size, library only.
Known limits of the ablations: they change the finished improver; they do not replay history. If the A/A control is significant at 99%, no positive verdict is issued.
## K. Reproduction
`REPRODUCE.md`.
## L. Authorization and evidence boundaries
Runs need `grant.json`: Ed25519-signed, expiring, phase-limited, compute-limited and bound to file hashes. The key belongs to the project, so this proves order and integrity, **not** independent approval. This stage may not change main, other branches, other repositories or the public status lines. Whatever happens, these stay: AGI: NOT ESTABLISHED. RSI: EXPERIMENTAL. LEVEL E: NOT ESTABLISHED. SECOND-ORDER RSI: NOT SUPPORTED. INDEPENDENT EXTERNAL REPLICATION: NOT ESTABLISHED.
Invention classes and the motif novelty rule: `docs/INVENTION_REGISTRY.md`, `novelty19.py`.
