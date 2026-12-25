# Rename test

Stage 20.36.2 · baseline `e49e58dd679c0f1297c8a4c00f3d167e4bae0f54` · implementation `f59667d18ef52b843b17d60951a1cfb74e225eb1` · 2026-12-25

**Definition.** For one fixed case, score the same input twice, once with other names. `rename_delta` is the largest absolute difference between the two scores over all cases, computed on unrounded 64-bit numbers. `rename_delta == 0.0` means bit-for-bit equal scores. The course of the search (each step's score and the number of evaluations) must be equal too.

**Determinism.** All random numbers come from fixed seeds. The neutral measurement does not put the names into those seeds, and it reads the fields of a policy in one fixed order. Nothing is rounded and nothing is averaged away.

| Result | Value |
|---|---|
| rename_delta | 0.0 |
| same_course | True |
| cases | 176 |
| expected_cases | 176 |
| published_measurement_policy_delta | 0.17148677759693365 |
| published_measurement_mechanism_delta | 0.19945823599318985 |
| different_policies_differ | 3 |
| different_policies_tried | 3 |
| different_mechanism_values | 5 |
| different_task_values | 3 |
| parameters_can_matter | True |
| ok | True |

The published measurement (default, unchanged) still depends on names: up to 0.171 for a policy and 0.199 for a mechanism. The published results stay as they are.

A constant score would also give 0.0. So the check also demands that different policies, mechanisms and tasks give different scores. Seven manipulations were tried, among them names back in the seed, constant scores and rounded scores; all fail. Fewer cases or an edited check are refused before anything runs.

The cases are in `governance/rename_cases.json`, fixed by hash. The first 116 were set before the first run. 60 were added after an attack test showed a blind spot; none was removed.

A confirmatory receipt without an exact `rename_delta` of 0.0 gets FAIL from the verifier.

**What it does not solve.** It removes one source of false gains, the luck of a name. It does not remove selection bias or the winner's curse. Those need fresh tasks after the selection.

AGI NOT ESTABLISHED. RSI EXPERIMENTAL. LEVEL E NOT ESTABLISHED. FULL RSI-X LOOP NOT ESTABLISHED. INDEPENDENT EXTERNAL REPLICATIONS: 0.
