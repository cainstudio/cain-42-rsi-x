# Limitations

1. **Constructed tasks.** REPAIR/MATH/CAUSAL are synthetic bandit/selection tasks with deterministic hidden structure. They test search-policy adaptation, not open-world intelligence.
2. **Human-authored substrate.** The grammar templates, evaluator, task generator, and acceptance rule were written by a human. "Autonomous invention" means the system composed/parameterized/validated/selected programs within that grammar without a human choosing the winner.
3. **Small statistical power.** 5 evaluation seeds and 15 sealed tasks (5/domain). Results are directional; confidence intervals are reported.
4. **No external replication.** Runs were executed in this environment, not by an independent lab.
5. **No claim of AGI or full RSI.** Evidence supports only a scoped claim: in this harness, G5 outperforms G0 on the preregistered sealed metric under equal per-generation discovery budget, and the improver policy was modified with measured effect.
6. **Transfer is narrow.** Transfer uses a different budget/split within the same synthetic family, not cross-domain real-world transfer.
7. **Compute honesty.** Discovery budget was fixed per generation (24 candidates). Policy self-mod used fixed 6 candidates and equal budget. Controls use same budgets.
