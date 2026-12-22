# Invention registry (frozen before training)

Two kinds of origin are kept apart. **Designed:** written by the AI author of this stage; this is ordinary engineering. **Found:** produced by the engine's own search during a signed run.

Classes: **N0** parameter change. **N1** recombination of existing parts. **N2** a structure absent from the frozen baseline and found by the engine, with a causal test showing it matters. **N3** new relative to the published literature. **N4** a new principle. N3 and N4 need outside evidence and are **not claimed** for anything here. Any reader may challenge a class: the diff, the ledger hash and the ablation for each item are published.

| ID | Mechanism | Origin | Problem | Falsifiable hypothesis | Ablation or control | Predicted sign | Failure condition | Highest class it can reach |
|---|---|---|---|---|---|---|---|---|
| I1 | Motif library: solver sub-expressions harvested, then offered as building blocks to later search | mechanism designed; **motifs found** | proposal vocabulary | removing the final library lowers held-out gain, and random motifs of the same kind do not replace it | `ABL library`, `ABL scrambled` | + | either contrast not supported | N2 (motifs) |
| I2 | Promotion rule as an evolvable expression | mechanism designed; **rules found** | which candidates get more testing | restoring the G0 rule lowers held-out gain | `ABL rule` | + | not supported | N2 (rules) |
| I3 | Evolvable gate, compute split, operator and vocabulary weights | designed; **settings found** | gate and allocation limits | restoring each group lowers held-out gain | `ABL gate`, `ABL alloc`, `ABL proposal`, `ABL vocab` | + | not supported | N0 to N1 |
| I4 | Self-applied control: the current improver's own settings drive the search for its successor | designed | the improver of the improver is fixed | SELF ends with a better improver than the same search driven by G0 forever | `P3` | + | not supported | second-order test, not an N class |
| I5 | Learned weights over limitation hypotheses | designed, used identically in both SELF and FROZEN | where to look for the next limitation | none: not tested on its own | none | – | – | N0 |

Specification: `src/meta19.py`, `src/rsi19.c` (mutate_genome, harvest). Cost of each arm: `PREREGISTRATION.md`. The strongest baseline for I1–I3 is the better of G0, the human-tuned arm H and the compute-matched arm B; the registered contrasts cover all three.

Engine-found items and their exact ledger hashes are added after training in `results/LINEAGE.md`. This table does not change after the freeze.
