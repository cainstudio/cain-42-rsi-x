# C5 Preregistration — paired second-order test with public randomness

**Status: PREREGISTERED. This file and `run_c5.py` are committed and pushed BEFORE drand round 6740340 (≈ 00:47:00Z on 2026-12-19) exists, and all randomness derives from that round.**
- Author: LA session 90ab58 (Claude Code), non-author of RSI-X G0–G10.
- Corrects the C4 flaws listed in [C4_AUDIT.md](C4_AUDIT.md).
- Status words: AGI NOT ESTABLISHED / RSI EXPERIMENTAL / FULL RSI NOT ESTABLISHED. This test cannot change them alone.

## Question
Does the RSI-X improver's policy-selection step (a second-order mechanism: choosing how to search for improvements) pick an improver policy that discovers **validated** improvements better than (H1) the frozen G0 policy and (H2) a randomly chosen mutated policy, at equal discovery budget on unseen tasks?

## Randomness (fixed now, unknown to anyone yet)
- drand mainnet chain `8990e7a9…b2ce`, **round 6740340**. At least 2 of 4 relays must agree.
- All salts are `sha256("<randomness>:c5:<tag>")`: candidate generation (`candidates`), screening (`s`), confirmation (`c`), and the random-arm index (`random_arm`).

## Procedure (run_c5.py at this commit, defaults = preregistered)
1. Generate K=8 policy mutations of G0 with `propose_policy_mutation`, seeded from the randomness.
2. **Screen:** evaluate each candidate on the SAME 20 screen episodes. The score is the mean **validated gain**: the best discovered mechanism's quality on disjoint screen-validation tasks minus the baseline mechanism's quality there (4 tasks per domain, 2 seeds). **Selected** = argmax; ties go to the lowest index.
3. **Random arm:** a uniform draw from the 7 non-selected candidates (index from randomness).
4. **Confirmation:** 200 episodes. In each episode, every arm sees the **identical** dev and validation tasks (common random numbers). The arms are:
   - frozen_g0
   - no_change: the G0 policy under a different search seed, i.e. the noise floor
   - selected
   - random
   - extra_compute: G0 with 2× discovery budget
   All arms other than extra_compute have discovery budget 24 and eval budget 16.
5. **Primary metric:** per-episode validated gain (as defined in step 2) on that episode's validation tasks. In-sample dev yield is secondary.

## Hypotheses and decision rule
- **H1:** mean(selected − frozen_g0) > 0.
- **H2:** mean(selected − random) > 0.
- Statistics: paired one-sided sign-flip permutation tests (20,000 draws), Holm correction over {H1, H2}, α = 0.05, and paired bootstrap 95% CIs (10,000 draws).
- A hypothesis is **SUPPORTED** only if its Holm p < 0.05 **and** its CI lower bound is > 0. **Verdict: SUPPORTED iff H1 is supported**; otherwise NOT SUPPORTED / INCONCLUSIVE.
- Descriptive only, no claims:
  - D1 extra_compute − frozen (does more compute explain any gain?)
  - D2 no_change − frozen (noise floor)
  - D3 the H1 contrast on in-sample yield (the optimism gap)
  - D4 selected − no_change

## Sample size rationale
- The C4 per-arm validated-gain SD was about 0.10, so a worst-case unpaired difference SD is about 0.14.
- With N=200, the minimum detectable effect is ≈ 2.8 × 0.14/√200 ≈ **0.028** at 80% power. Common random numbers should shrink the SD.
- The runtime is about 1–2 minutes, so N is limited by design, not compute.
- A 2-episode smoke test, using randomness "DEV-SMOKE-NOT-CONFIRMATORY" and **not** this round, was run only to check that the code executes. It is not data for this test.

## Integrity
- Run from this commit with `python3 experiments/c5_paired_second_order/run_c5.py --round 6740340`.
- Raw per-episode rows are saved in `results.json`.
- Any deviation goes in DEVIATIONS.md and makes the result exploratory.
- G0–G10 and C1–C4 artifacts are not modified.
- Scope: synthetic harness only. The improver's mutation operators and templates are human-authored. A positive result would show that *selection among human-defined policy mutations* helps; it would **not** show autonomous invention or compounding.
