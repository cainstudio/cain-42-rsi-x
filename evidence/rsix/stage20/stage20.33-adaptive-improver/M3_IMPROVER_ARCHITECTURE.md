# M3: the adaptive improver

An opt-in engine, `--engine adaptive`, inside the existing loop. The default engine and the engines `race` and `paired` are unchanged.

## Separate, immutable objects, each with its own hash
| Object | Holds |
|---|---|
| SolverCapability | The solver: 16 weights that trusted code interprets. No program is run |
| SearchStrategy, SearchPolicy, ResourceAllocation | Fixed by the version; a lineage cannot change them |
| OperatorEffectiveness | How often each kind of change was tried and what it gained |
| Uncertainty | Squared effects per feature, and how much of them is measurement noise |
| SearchExperience | How much was seen, over how many generations |
| CandidateProvenance, EvaluationHistory | Where each candidate came from and every score, in order |

`Knowledge` is what can be handed to another lineage. It holds no weight, no sign, no task, no name and no permission.

## Requirements and where they are met
| Requirement | How | Test |
|---|---|---|
| Score-informed | Candidates are proposed in three batches; each uses the scores before it | replay |
| Exploration and uncertainty | Thompson-style choice; a feature seen rarely gets more tries; a fixed share is random | code |
| Names do not matter | They never enter the search | `test_names_do_not_influence_the_search` |
| Nothing from the exam reaches the search | The ledger draws the exam after the candidate is fixed | `test_exam_of_the_adaptive_engine` |
| Learned state cannot grant itself anything | Strict loading; budgets and policy must stay equal | `test_forged_search_knowledge` |
| Reproducible | [`replay_adaptive.py`](../../../../verification/replay_adaptive.py) repeats every search from the ledger | `test_generation_can_be_replayed_and_forged_counts_are_found` |

The exam (`paired_gate.v3`) has 450 new tasks, 150 from each of three families, every one with its own variant. The offline verifier draws the same exam with separately written code and checks every optimum by another method.
