# Audit of C4 (commit 5fe8549) by LA session 90ab58 — why C4 cannot answer its question

C4 reported NOT SUPPORTED. That verdict stands, but its design has two flaws, and they also undermine the one "significant" contrast it reported.

1. **The arms were not paired.** `eval_one` builds the task salt as `f"c4_confirm_{label}_{ep}"`, so each arm saw **different tasks** in episode *ep*.
   The preregistration (§4) promised the opposite: "same episode index uses the same confirmation task salt/seed family across all groups".
   - Evaluation is deterministic for a given salt: the same policy and salt run twice gives identical scores.
   - The identical G0 policy scores 0.1416 vs 0.3594, 0.2403 vs 0.2456 and 0.1702 vs 0.3432 under the `frozen_g0` vs `no_change` salts, for episodes 0–2.
   - So the "paired" CIs are really unpaired comparisons across different task draws.
2. **The "random" control was not random.** `random_policy = screen[-1]["policy"]` is the **worst-screened** candidate (screen mean 0.0734, last of 8), while the preregistration says "one random policy mutation sampled".
   The one CI that excluded 0, selected − random = +0.052 [0.006, 0.101], compares the best-screened candidate with the worst-screened one, so it is expected by construction.
3. Selection and the primary metric used in-sample dev yield. The screen salt also contained the policy id, so each candidate was screened on different tasks.
4. Salts and seeds were fixed in code. Nothing excludes a trial run before the preregistration commit. No C4 result file was found on this host before 5fe8549, but that cannot be proven.

**C5** ([PREREGISTRATION.md](PREREGISTRATION.md)) corrects all four.
