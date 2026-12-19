# RSIX Bottleneck Map (ranked)

Ranking criteria: expected impact on second-order RSI measurement/achievement, implementation cost, experimental uncertainty.

| Rank | Bottleneck | Evidence | Impact | Cost | Uncertainty | Next action |
|---:|---|---|---:|---:|---:|---|
| 1 | **Selection/acceptance false positives from noisy dev estimates** (dev>hold gap) | Plateau diagnosis: G2/G3 dev-positive but holdout-negative; accepted only 4/240 candidates total | High | Low | Medium | Add uncertainty-aware acceptance (multi-seed/CI or conservative margin) and measure false-accept/reject tradeoff |
| 2 | **Second-order experiment underpowered/noisy** | 30-episode confirmatory delta +0.00525, CI [-0.02055,0.03087], p=0.332 | High | Medium | Medium | Power analysis + larger confirmatory episode count with fixed compute budget |
| 3 | **Policy mutation search too small/shallow** | 8 candidates x 3+3 episodes; small knob space | Medium | Low | Medium | Richer mutation operators over policy/search strategy (including acceptance rule) with ablation |
| 4 | **Invention space bounded by human templates** | 6 fixed templates in `invent.py` | High | High | High | Add compositional/program-synthesis operators over validated primitives (bounded, safe) |
| 5 | **Mechanism discovery objective misaligned** (dev-only inner loop) | `evaluate_policy` accepts by dev improvement | Medium | Low | Low | Use holdout-aware inner selection / two-stage score |
| 6 | **Transfer too synthetic** | SCHED/ROUTE same harness family | Medium | Medium | High | Add structurally different external-style synthetic families / imported benchmarks with provenance |
| 7 | **Small sealed evaluation (5 seeds)** | wide CIs on per-gen means | Medium | Low | Low | More seeds for confirmatory only; keep prereg |

## Highest-value immediate bottleneck
Selection reliability + second-order measurement power. Without reliable acceptance and adequate power, real improver gains cannot be distinguished from noise.
