# Prior work and the "first" claim (started 2026-12-22, before any campaign result)

**Current answer: no "first" claim is supported.** This is a short search, not a systematic review. Nothing here influences a verdict.

## Closest earlier work found
| Work | What it reports about improving the improver | How far this was read |
|---|---|---|
| Zelikman et al., *Self-Taught Optimizer (STOP)*, [arXiv 2310.02304](https://arxiv.org/abs/2310.02304), listed by Microsoft Research | a seed improver program is run on its own code; the improved improver does better on downstream tasks. The authors say it is not full recursive self-improvement because the language model is unchanged | search summary only |
| Zhang et al., *Darwin Gödel Machine*, [arXiv 2505.22954](https://arxiv.org/abs/2505.22954) | a self-modifying coding agent; ablations without self-improvement and without open-ended exploration | search summary only |
| Zhang et al., *Hyperagents*, [arXiv 2603.19461](https://arxiv.org/abs/2603.19461), code under facebookresearch | "the meta-level modification procedure is itself editable"; meta-level improvements "transfer across domains and accumulate across runs" | abstract only |
| Li et al., *Better at Tasks, Better at Self-Improvement?*, [arXiv 2612.16674](https://arxiv.org/abs/2612.16674), one author at Tencent | swaps evolved and original meta-agents on the same starting agents, with corrected tests; mixed result; horizon of three generations for its own method | main text |
| Chen, Zhu, Zheng, *Auditing the Product, Not the Recursion*, [arXiv 2610.27610](https://arxiv.org/abs/2610.27610) | audit of 114 studies: of 26 that claim a better improvement procedure, 4 compare earlier and later procedures "from identical starting artifacts at a matched budget" | abstract only |
| Irie et al., *A Modern Self-Referential Weight Matrix*, [ICML 2022](https://proceedings.mlr.press/v162/irie22b.html); self-referential learning goes back to Schmidhuber (1987) | networks that learn to change themselves, described as meta-learning recursively | search summary only |

## What this means for Stage 20
* Systems that edit their own improvement procedure existed before, some with company authors. "First to close the RSI loop" would need one agreed definition and a full review showing that none of them meets it.
* The transplant tests (`TM-T0`, `TS-TM`) follow the comparison the 2610.27610 audit asks for: earlier and later improvers, the same starting genome, the same seeds and the same budget.
* Stage 20 evolves settings, formulas and small program fragments of a search engine on synthetic tasks. It does not evolve a language-model agent or write new source code.

## Levels of "first" that must be kept apart
| Claim | Needed | Status |
|---|---|---|
| First engineering demonstration | priority review | NOT CLAIMED, earlier systems exist |
| First controlled demonstration under a stated definition | a passing campaign and a systematic review | OPEN |
| First externally replicated | replication by an unrelated party | OPEN, 0 received |
| First externally audited | an outside audit | OPEN |
| First sustained compounding | compounding passes, and a systematic review | OPEN |

Still to do: read STOP, DGM, Hyperagents, Meta^n (2608.24735) and MetaRSI (2609.06396) in full against the criteria in `closure19.py`.
