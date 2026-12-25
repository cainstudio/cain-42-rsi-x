# RSIX bottleneck map (ranked; session b731b1)

| Rank | Bottleneck | Evidence | Expected impact if fixed | Cost | Uncertainty |
|---|---|---|---|---|---|
| 1 | **The second-order objective is in-sample.** Policies are selected and adopted on `improvement`, which is mostly winner's curse | in-sample 0.19 vs validated 0.06; correlation 0.15–0.21 (dev, 400 episodes) | high: adoption would start tracking real discovery ability | low: score returned mechanisms on held-out tasks and seeds | low |
| 2 | **Adoption tests are underpowered:** 3 + 3 meta-episodes, strict `>` | SD about 0.07–0.12 vs effect about 0.013; P(correct ordering at 3 episodes) about 0.6 | high | low: episodes cost about 0.06 s; use a sequential paired test (cf. PS1 R3: 8/16/32 looks) | low |
| 3 | **Human-template ceiling:** invention = parameterising 6 templates | `invent.py` | decisive for Level 3; unknown for performance | high: needs a typed program space for arm-selection policies (primitives: statistics, index rules, elimination schedules) with sandboxed evaluation | high |
| 4 | **Single lineage:** no replication across lineages | G0–G10 is one run | medium: makes compounding claims testable | low | low |
| 5 | **Narrow policy space:** knobs only | `self_modify.py` | medium | medium: let policies edit the acceptance rule and the evaluation allocation | medium |
| 6 | **Transfer families share a generator** | `evaluator.py:make_task` | needed for Level G | medium | medium |
| 7 | **Historical code not versioned:** lineage not reproducible | re-execution diverges at G3 | integrity | low: git and immutable per-generation code snapshots | low |

Most consequential now: **1 and 2.** They decide whether any self-modification can be told apart from noise. SO2 tests whether the self-modified policies are better on the corrected (validated) metric, as a necessary first step.
