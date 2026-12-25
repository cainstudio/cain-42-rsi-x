# RSIX architecture audit (session b731b1)

## What the system is [F]
- **Task:** budgeted best-arm identification. Choose the best of n noisy Bernoulli "candidates" with a fixed number of pulls. Domains REPAIR/MATH/CAUSAL differ only in n, noise and quality structure; SCHED/ROUTE use the same generator style (`evaluator.py:make_task`).
- **Solver ("mechanism"):** an arm-selection program. Either parameters of a built-in strategy, or code instantiated from **6 human-written templates** (`invent.py`: epsilon_decay, softmax, ucb, successive-halving variants, ucb_tuned, greedy_then_ucb), with sampled numbers.
- **Improver:** `generate_candidates` (mutate, crossover, strategy switch, novelty, local refine, compose_hybrid) plus `invent_mechanisms` (template instantiation). Accepts a candidate if its dev score beats the incumbent's by more than `accept_margin`.
- **Self-modification ("second order"):** `propose_policy_mutation` changes 1–2 policy knobs (`invention_quota`, `accept_margin`, `selection_ucb_c`, an operator weight, budgets). Adoption: best of 8 by mean `improvement` on 3 dev meta-episodes, then adopt if it beats the parent on 3 hold meta-episodes, with no margin.
- **Second-order metric:** `evaluate_policy(...)["improvement"]`, best dev score minus incumbent dev score **on the same tasks and seed used for selection** (`evaluator.py:223`).

## Structural limits
1. **The human-template ceiling is total.** No component can create a new algorithmic structure. "Invention" means picking a template and sampling numbers **[F]**.
2. **The improver's search space is a handful of numeric knobs.** Policy mutation cannot add operators, change the acceptance rule or change how candidates are evaluated **[F]**.
3. **The meta-objective is in-sample.** It rewards policies that make noisier, more numerous comparisons. It does not reward finding mechanisms that validate **[F]** (dev: correlation with validated yield 0.15–0.21).
4. **Adoption tests are underpowered.** A 3-episode comparison has single-episode SD about 0.07–0.10 against effects of about 0.01–0.02. The chance of a correct decision is about 0.6 **[F]** (`dev/metanoise/metanoise_N400.json`).
5. **One lineage, no seeds over lineages.** G0–G10 is a single trajectory, so between-lineage variance is unknown **[F]**.
6. **Snapshot integrity:** code changed between G5 and G6 without versioning; the historical policy lineage cannot be regenerated **[F]**.
