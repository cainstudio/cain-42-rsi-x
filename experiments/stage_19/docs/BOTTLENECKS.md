# Bottleneck analysis (development families only, before the freeze)

Effects are changes in mean lineage gain against a G0 baseline of 0.0349 on this diagnostic set. ± is one standard error. One factor was changed at a time. These are exploratory numbers and were used to design the search space.

| Rank | Limitation | Class | Evidence | Effect if relaxed |
|---|---|---|---|---|
| 1 | Search compute per lineage | observed | 4× budget | +0.0073 ± 0.0011 |
| 2 | Acceptance gate too strict for small real gains | observed | gate z = 1 instead of 1.984 | +0.0030 ± 0.0011 |
| 3 | Proposal vocabulary lacks useful building blocks | observed | richer vocabulary | +0.0028 ± 0.0011 |
| 4 | Real candidates become rare after the first retained edit | observed | P(a real candidate exists) falls from 0.681 to 0.426; true retains per generation from 0.298 to 0.221 | not isolated |
| 5 | Compute split across screening stages | suspected | K 48 with screen 12: +0.0019; smaller generations: +0.0015 | within noise |
| 6 | Larger validation sample | tested, no benefit | validation 400 | −0.0018 |
| 7 | Constant-tuning operator | tested, no benefit | | −0.0012 |
| – | Library gain comes from motif content, not from switching the operators on | tested | good motifs +0.0041 to +0.0048 (± 0.0006), exact seed copy +0.0004, six random motifs −0.0013 on average | `development/evidence/library_check.out` |
| – | Little headroom at 13,184 runs per lineage | observed | four times the compute: +0.0044 ± 0.0007 | reason for the smaller budget |
| – | Supply of good improver edits after the first adoption | observed | 2 to 3 adoptions in 8 cycles, later ones worth about 0.001 to 0.003 | target of the edit-supply redesign |
| – | Small effects against lineage noise (SD about 0.03) | measurement | | needs many lineages |
| – | The improver cannot edit its own source or authorise its own runs | governance | by design | not relaxed |
| – | One expression language, small problem sizes | theoretical | | outside this stage |

Rank 1 matters for interpretation: more compute alone helps. That is why arms D2, D4 and D8 (more deployment compute) and NONMETA (equal total compute, no improver search) are preregistered controls.
