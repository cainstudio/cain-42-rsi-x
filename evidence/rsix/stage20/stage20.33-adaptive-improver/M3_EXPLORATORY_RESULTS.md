# M3 results: no useful improvement of the improver was found

**The criterion fixed before the run was not met. Exploratory; run by the project itself; synthetic tasks.**

Question: does search knowledge from other lineages help a fresh lineage that starts from the same solver with the same 324 task runs?

## Final run, once, on fresh names, 60 pairs per family
| Comparison | PACK and JOBS, seen by donors (120 pairs) | LINK, never seen by donors (60 pairs) |
|---|---|---|
| **learned minus empty** | **+0.0119 [+0.0028, +0.0210]** | **-0.0141 [-0.0257, -0.0025]** |
| **learned minus shuffled** | **-0.0002 [-0.0082, +0.0078]** | -0.0031 [-0.0103, +0.0040] |
| learned minus frozen improver | +0.0131 [+0.0031, +0.0231] | -0.0093 [-0.0225, +0.0038] |
| learned minus random search | +0.0167 [+0.0082, +0.0252] | +0.0102 [-0.0027, +0.0230] |
| empty minus frozen | +0.0012 [-0.0051, +0.0075] | +0.0048 [-0.0009, +0.0105] |
| donor's solver alone minus learned | +0.0324 [+0.0255, +0.0393] | -0.0149 [-0.0311, +0.0013] |

Numbers are shares of the exact optimum; brackets are 95% paired t intervals, **not corrected** for the many comparisons.

**What it means**
- Learned knowledge beat none, but **the same knowledge with its content scrambled did exactly as well**. So the gain does not come from what was learned about features. One possible reason, not tested: any inherited experience makes the search follow its scores less hastily.
- On the unseen family it did harm.
- Learning inside one run did not help either.
- What a lineage can usefully pass on here is its solver. That is first-order improvement.

## All designs
| Design | Names | Pairs, PACK and JOBS | learned minus empty | learned minus shuffled |
|---|---|---|---|---|
| 1 | `dev-A` | 40 | +0.0034 [-0.0059, +0.0126] | +0.0086 [-0.0005, +0.0177] |
| 2 | `dev-B` | 80 | +0.0047 [-0.0057, +0.0150] | -0.0001 [-0.0105, +0.0102] |
| 2, final | `fresh-1` | 120 | +0.0119 [+0.0028, +0.0210] | -0.0002 [-0.0082, +0.0078] |

## Kinds of improvement, kept apart
| Kind | Result |
|---|---|
| First-order: a better solver | Yes, on these tasks. In the recorded lineage 0.692 to 0.915, with 3 of 5 candidates adopted |
| Second-order: a better improver | **NOT ESTABLISHED** |
| Repeated second-order | NOT ESTABLISHED, not tested, because the step before it failed |
| Transfer to an unseen family | Not shown; knowledge did harm there |
| Sustained compounding | Not shown. The recorded lineage stood still in generations 4 and 5 |

[Plan](EXPLORATION_PLAN.md) · [designs](DESIGNS.md) · [all statistics](fresh-1.txt) · [raw pairs](fresh-1.json). No preregistration file exists, because nothing was frozen for a confirmatory test.
