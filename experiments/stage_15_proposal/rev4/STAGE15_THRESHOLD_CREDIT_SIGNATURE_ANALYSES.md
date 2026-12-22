# Stage 15 rev4: τ sensitivity (X11), multi-step credit (X12), library signature (X13)

**REVIEW PROPOSAL — NOT FROZEN — NOT AUTHORIZED.**

Status words: **VERIFIED** · **PROPOSED** · **OPEN** · **NOT TESTABLE** · **NOT AUTHORIZED** (defined in `STAGE15_BLOCKER_REGISTER.md`).

All three blockers stay **OPEN**. Numbers marked VERIFIED are reproduced by the rev4 verifier from `threshold_sensitivity15_rev4_output.json` and `signature15_rev4_output.json`.

## 1. X11: donor-change threshold τ

**τ = 0.147 stays PROPOSED.** Nothing here changes it, and τ may not be tuned on Stage 15 results. The only learned states used are the 32 published Stage 13 `B13_NONE_ADAPT` final states (descriptive).

### 1.1 τ under alternative conventions (VERIFIED; noncentral chi-square route, independent of rev3's simulation)

| Shape of the departure | α | Power 0.5 | Power 0.8 | Power 0.9 |
|---|---|---|---|---|
| Even over 12 cells (rev3 convention) | 0.05 | 0.112 | **0.148** | 0.166 |
| Even over 12 cells | 0.01 | 0.138 | 0.173 | 0.190 |
| Stratified by mode (5 × 12 cells) | 0.05 | 0.158 | 0.202 | 0.224 |
| Stratified by mode | 0.01 | 0.191 | 0.232 | 0.253 |
| Concentrated on 2 cells | 0.05 | 0.046 | 0.060 | 0.068 |
| Concentrated on 2 cells | 0.01 | 0.056 | 0.071 | 0.078 |

Decisions per recipient N (even shape, α 0.05, power 0.8): 96 → 0.209; 144 → 0.171; 192 → 0.148; 288 → 0.121; 384 → 0.105.

rev3's τ reproduces (0.1479). Across non-concentrated conventions at α 0.05 and N 192, τ ranges **0.11–0.22**. The concentrated shape is easier to detect and is not the least-detectable case, so it does not define τ.

### 1.2 Donor eligibility (VERIFIED, descriptive)

| Stage 13 shrunk states | median D | min D | share ≥ 0.147 | share ≥ 0.202 |
|---|---|---|---|---|
| As measured | 0.283 | 0.177 | 1.00 | 0.94 |
| Every learned pseudo-count halved (stand-in for learning from half as many credit events, see X12) | 0.190 | 0.119 | 0.81 | 0.41 |

Bootstrap probability that the rule (median ≥ τ and at least 78 of 131 donors ≥ τ) passes, if Stage 15 donors resembled these states:
- as measured: 1.00 at every τ up to 0.225; 0.965 at 0.25;
- halved learning: 1.00 at τ = 0.147; 0.53 at 0.175; **0.00 at 0.20 and above**.

So the choice between 0.147 and a stratified ~0.20 could decide whether Part III is testable at all, if Stage 15 donors learn less than Stage 13's did. This is why the convention must be fixed before any Stage 15 donor state is measured.

### 1.3 Prespecified NOT TESTABLE outcome (PROPOSED wording for the prereg)

> If, evaluated on donor states only and before any recipient outcome is unsealed, the median D over all donors is below τ, or fewer than k_min donors (78 of 131; 74 of 125; 71 of 118; 64 of 105 after attrition) have D ≥ τ, then Part III (H6a–c, H7, H8) is **NOT TESTABLE**. No Part III verdict is issued. The D distribution and all recipient outcomes are reported descriptively. The result may not be re-analysed with a lower τ, another convention, or a subset of donors, and Part III may not be re-run under the same prereg.

## 2. X12: credit from multi-step mutations

**Mechanism (from code).** In `experiments/stage_13/src/search12.py`, meta credit is skipped when `op_p not in MUT_OPS`. Factor A's multi-step candidates carry `_op = "multi"`, so under rev3's default they add no credit: neither the per-candidate updates nor the +3 retain bonus.

**Consequences of each rule:**

| Rule | Causal reading of a credited event | Cost | Bias direction |
|---|---|---|---|
| **Zero credit** (rev3 default) | Clean: one operator, one outcome | After a retain, 12 of 24 proposals per generation are multi-step under factor A, so up to half of post-retain credit events are lost; a retain found by a multi-step candidate teaches nothing | Toward a null transplant effect (conservative for claims); risks "nothing learned" rather than "nothing transfers". The H6d precondition partly guards against this, and §1.2 shows the testability risk |
| **Fractional credit** (1/k to each of k operators) | Weak: assumes additive, equal contributions; neutral "hitch-hiker" operators get credit | No extra compute | Unknown; spreads credit onto operators that may have done nothing, which can make D larger without making θ more useful |
| **Verified causal credit** (leave-one-out replay of each sub-step on the screen suite) | Strongest: credit only to sub-steps whose removal lowers the screen score | Extra evaluations for every credited multi-step candidate (a new component and a compute change; affects equal-compute accounting) | Least biased in principle; adds a learned attribution step that itself needs validation |

**Recommendation (PROPOSED; needs independent approval before implementation):** keep **zero credit** for the confirmatory study. It is the only rule whose credited events have an unambiguous causal reading without new machinery, and its bias runs against the hypothesis rather than for it. Its cost must be stated in the prereg, and the H6d / τ decision (§1) must be made knowing that donors may learn from fewer events. Verified causal credit is the better long-run design but is new, untested code (X7) and changes the compute accounting.

This recommendation was not chosen for its effect on the chance of a favourable result. Zero credit lowers that chance.

## 3. X13: library-overlap signature

**Question.** Is the 12-position signature (`core12.expr_probe_vec`: argmax and argmin over 6 fixed probes) adequate for deciding that a U-library primitive is a near-duplicate of a V primitive (rev3 rule: at most 1 of 12 positions differs)?

**Method.** `signature15_rev4.py` takes every unique primitive in the published Stage 13 libraries (762), and random expressions from `search12.rand_tree12` with uniform, `max`-dominant and feature-`m`-dominant operator frequencies (400 each). The functional reference, independent of both signatures, is the mean Spearman rank correlation of values across arms on 40 fresh synthetic probe states; ≥ 0.95 counts as a functional near-duplicate. The candidate high-resolution signature uses full rank vectors on 32 fixed probe states. No task data are used.

**Results (VERIFIED):**

| Material | Distinct 12-position signatures | 12-position rule: matches that are functionally different | 12-position rule: functional duplicates it separates | 32-probe rule: functionally different matches | 32-probe rule: duplicates separated |
|---|---|---|---|---|---|
| Stage 13 primitives (762; 289,941 pairs) | 274 | **32.9%** | **20.4%** | 18.1% | 3.1% |
| Random, uniform operators | 166 of 400 | 11.1% | 4.2% | 11.9% | 0.5% |
| Random, `max` dominant | 102 of 400 | 14.3% | 10.1% | 16.1% | 0.1% |
| Random, feature `m` dominant | 68 of 400 | 2.6% | 5.1% | 0.01% | 0.0% |

Matched pairs under the 12-position rule have functional similarity as low as 0.49 (median 0.999).

**Conclusion.** The 12-position signature captures superficial similarity (where the maximum and minimum fall on six probes), not functional similarity. On real primitives a third of its matches are functionally different, and it misses a fifth of real duplicates. It is **not adequate** for the overlap rule. The 32-probe rank signature is better, especially at not separating duplicates, but still calls 18% of its matches duplicates that the reference does not. That partly reflects the reference's own arbitrary 0.95 cut. Operator frequency changes the collision rate a lot (68–166 distinct signatures per 400 expressions), so a fixed threshold behaves differently across lineages.

**PROPOSED:** replace the 12-position rule with the 32-probe rank signature (mean Spearman ≥ 0.95) for the U-library overlap check, with the reviewer asked to judge the threshold. rev3 and earlier results are unchanged; Stage 13 and Stage 14 used `expr_probe_vec` for deduplication, and that remains as recorded.

AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED · SECOND-ORDER RSI: NOT SUPPORTED · INDEPENDENT EXTERNAL REPLICATION: NOT ESTABLISHED
