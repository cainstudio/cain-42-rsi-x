# SO2 preregistration: does RSI-X self-modification produce a policy that discovers better-*validating* mechanisms at equal compute?

Session b731b1 (CAIN-42 LA node), 2026-12-19. **Frozen at the commit that adds this file. That commit is pushed to `cainstudio/cain-42-rsi-x`, branch `research/b731b1`, before the seed beacon below exists.**

## Background (development findings, `research/b731b1/dev/`)
1. **The harness's second-order metric is in-sample.** `evaluate_policy` returns `improvement` = best dev score − incumbent dev score, measured on the same tasks and seed used to choose the best. On 400 development episodes:
   - in-sample yield is about 0.19, but validated yield (the returned mechanism re-measured on independent tasks and seeds) is about 0.06;
   - their correlation is 0.15–0.21.
2. **Validated yield, development, 400 episodes:**
   - G5 policy − G0 policy: +0.0133 [+0.0016, +0.0250];
   - G9 policy − G0 policy: +0.0153 [+0.0034, +0.0272].

   This is exploratory: the metric was chosen after looking.
3. **The published G0–G5 policy lineage does not reproduce with the surviving code** (diverges at G3). This study therefore takes the **published policy files** (`generations/G0|G5|G9/config.json`) as given objects. It asks whether they are better improvers, not whether the lineage that produced them is reproducible.

## Question
At an equal discovery budget, does the improver policy that RSI-X's self-modification adopted produce mechanisms with higher **validated** quality gain than the frozen G0 policy?

## Design
- **Code:** `research/b731b1/so2/so2.py` and `analyze_so2.py` at this commit. The harness code in `improver/` is used unmodified, as at `main` 4d443f3.
- **Seeds:** drand mainnet (chain hash 8990e7a9aaed2ffed73dbd7092123d6f289930540d7651336225dc172e51b2ce), **round 6740310**, scheduled for 2026-12-19T00:32:00Z. `BEACON_HEX` = that round's `randomness` field, fetched from at least 2 relays and checked to be identical. Episode `i` uses salt `SO2|{BEACON_HEX}|{i}`.
- **N = 2000 episodes,** i = 0..1999. No interim looks, no optional stopping, no exclusions.
- **Arms, all paired by episode:**

| Arm | What it is | Discovery budget |
|---|---|---|
| G0 | frozen policy `policy_g0` | 24 |
| G5 | `pol_3f247f3d`, adopted by self-modification at G4 | 24 |
| G9 | `pol_704f87a5`, adopted at G9 | 24 |
| RANDOM_EDIT | a fresh harness `propose_policy_mutation` of G0 per episode, with budgets reset to G0's | 24 |
| G0_2X | G0 with discovery budget 48 (additional-compute control) | 48 |

- **Primary metric: validated yield.** The quality of the mechanism returned by `evaluate_policy(policy, salt, dev_per_domain=3, seeds=[7, 8])`, minus the quality of the harness baseline mechanism. Both are measured on `make_task_suite(salt, "so2hold", 4, 16)` with seeds 101–105, which `evaluate_policy` never sees.

## Hypotheses and decision rules
| | Hypothesis | Test | Supported if |
|---|---|---|---|
| **H1** (primary) | validated yield G5 − G0 > 0 | paired, one-sided normal test | Holm over {H1, H2} at family α = 0.025 (one-sided) |
| **H2** (primary) | validated yield G9 − G0 > 0 | same | same |
| H3 (secondary) | G5 − RANDOM_EDIT > 0 | one-sided α = 0.025, unadjusted, reported as secondary | |
| D1 (descriptive) | G0_2X − G0 | | |
| D2 (descriptive) | correlation of in-sample vs validated yield, per arm | | |
| D3 (descriptive) | in-sample contrasts G5 − G0 and G9 − G0 | | |

- **Verdict:** `SECOND_ORDER_SUPPORTED_BOTH`, `…_G5_ONLY`, `…_G9_ONLY`, or `NOT_SUPPORTED`.
- **Power:** development SD of paired differences is about 0.12. At N = 2000 the SE is about 0.0027.
  - For a true effect of +0.013, power is about 0.99 at α = 0.0125.
  - For half that effect (+0.0065), power is about 0.5.

## What a positive result would and would not mean (fixed now)
- **It would mean:** within this synthetic harness (best-arm identification tasks REPAIR/MATH/CAUSAL), a policy adopted by RSI-X's own self-modification step discovers mechanisms that validate better than the frozen G0 policy's, at equal discovery compute. That is a **narrow, internally confirmed second-order improvement.**
- **It would not mean:**
  - the adoption process was reliable (it used the in-sample metric);
  - compounding, or transfer to other task families;
  - autonomous invention (mechanisms come from human-written templates; policy knobs are human-defined);
  - independent replication (run by a CAIN-42 Claude session);
  - any change to AGI / RSI / FULL RSI status.
- **Provenance:** the harness's author is unknown (see the cain43 HQ audit). This study and its code are HUMAN-DESIGNED by session b731b1.

## Compute
Each episode runs 5 `evaluate_policy` calls (discovery evaluations 24, 24, 24, 24, 48) plus held-out measurements. Development timing is about 0.3 s per episode on 1 core, nice 15.
