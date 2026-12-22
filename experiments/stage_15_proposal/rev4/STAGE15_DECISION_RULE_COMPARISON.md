# Stage 15 rev4: SUPPORTED decision-rule comparison (blocker X4)

**REVIEW PROPOSAL — NOT FROZEN — NOT AUTHORIZED.**

Status words: **VERIFIED** · **PROPOSED** · **OPEN** · **NOT TESTABLE** · **NOT AUTHORIZED** (defined in `STAGE15_BLOCKER_REGISTER.md`).

**Status.** The numbers are **VERIFIED** (`decision_rules15_rev4.py` → `decision_rules15_rev4_output.json`, 20,000 simulations per cell, reproduced by the verifier). **No rule is chosen**: X4 stays **OPEN**. This comparison was computed before any Stage 15 data exist. It goes to the independent operator for a documented decision before preregistration; choosing after seeing outcomes is prohibited.

## 1. The candidate rules

Notation: estimate m, standard error se, two-sided level α (the test's own level), CI [L, U] at 1 − α; equivalence uses the 1 − 2α interval [Le, Ue].

| Rule | SUPPORTED when | Other outcomes |
|---|---|---|
| **A**: significance with a prespecified direction | t > t(1 − α/2), in the preregistered direction | NO EFFECT if TOST at ±SESOI passes; otherwise INCONCLUSIVE. The estimate and CI are reported, but SUPPORTED claims only that the effect is positive |
| **B**: significance plus point estimate ≥ SESOI (rev3) | significant **and** m ≥ SESOI | TRIVIAL if significant and m < SESOI; NO EFFECT by TOST; otherwise INCONCLUSIVE |
| **C**: confidence-interval zones | **C-strict:** L ≥ SESOI (MEANINGFUL). **C-lenient:** MEANINGFUL, or POSITIVE-UNSIZED (L > 0, L < SESOI, U > SESOI) | TRIVIAL-POSITIVE (L > 0, U ≤ SESOI); NEGLIGIBLE (Le > −SESOI and Ue < SESOI); otherwise INCONCLUSIVE |

Conjunctive claims (R2, R5): SUPPORTED only if every component is SUPPORTED under the same rule.

## 2. P(SUPPORTED) by true effect

| Claim (n) | Rule | 0 × SESOI (false positive) | 0.5 × (trivial effect) | 1.0 × | 1.25 × | 1.5 × |
|---|---|---|---|---|---|---|
| H2a (82) | A | 0.0039 | 0.188 | 0.805 | 0.958 | 0.995 |
| | B | 0.0003 | 0.037 | 0.503 | 0.812 | 0.962 |
| | C-strict | 0.0000 | 0.000 | 0.005 | 0.038 | 0.184 |
| | C-lenient | 0.0039 | 0.188 | 0.805 | 0.958 | 0.995 |
| H3 main effect (82) | A | 0.0029 | 0.760 | 1.000 | 1.000 | 1.000 |
| | B | 0.0000 | 0.000 | 0.501 | 0.962 | 1.000 |
| | C-strict | 0.0000 | 0.000 | 0.004 | 0.151 | 0.760 |
| | C-lenient | 0.0001 | 0.236 | 0.997 | 1.000 | 1.000 |
| R2 = H4a–c (88) | A | 0.0003 | 0.112 | 0.842 | 0.982 | 0.999 |
| | B | 0.0000 | 0.002 | 0.251 | 0.676 | 0.941 |
| | C-strict | 0.0000 | 0.000 | 0.000 | 0.009 | 0.117 |
| | C-lenient | 0.0003 | 0.112 | 0.842 | 0.982 | 0.999 |
| R5 = H6a–c (131) | A | 0.0002 | 0.115 | 0.839 | 0.981 | 0.999 |
| | B | 0.0000 | 0.001 | 0.253 | 0.667 | 0.939 |
| | C-strict | 0.0000 | 0.000 | 0.000 | 0.010 | 0.113 |
| | C-lenient | 0.0002 | 0.115 | 0.839 | 0.981 | 0.999 |

False negative at the SESOI (1 − P(SUPPORTED) at 1.0 ×): A 0.16–0.20 (0.00 for the precise H3 contrast); B about 0.50 for single comparisons and 0.75 for three-way conjunctions; C-strict about 0.995–1.0.

## 3. What each rule means for interpretation

| Rule | A SUPPORTED verdict means | Easier to support | Harder to support | Main risk |
|---|---|---|---|---|
| A | "There is a positive effect" (size reported separately) | Every claim; R2 and R5 reach 0.84 at the SESOI | Nothing | Trivial effects get SUPPORTED: 11–76% of the time at half the SESOI, the most for precise tests such as H3 (0.76) |
| B | "Positive, and the estimate reached the SESOI" | — | Every claim at exactly the SESOI (capped near 0.5; 0.25 for three-way conjunctions) | A real effect at the SESOI is missed half the time; the verdict depends on a point estimate rather than an interval |
| C-strict | "The effect is shown to be at least the SESOI" | — | Everything: near zero at the SESOI; needs about 1.5 × SESOI and a precise design | Under the current n, almost nothing can be SUPPORTED; honest but uninformative |
| C-lenient | "Positive, and a meaningful size is not excluded" | Same as A in imprecise designs | Precise designs, where it separates TRIVIAL-POSITIVE (H3: 0.24 vs A's 0.76 at half the SESOI) | Wording must make clear that the size is not shown |

## 4. Observations for the operator (not a recommendation of a rule)

1. In the imprecise designs (H2a, R2, R5) A and C-lenient give identical numbers: when an effect is significant, its CI still reaches above the SESOI. They differ only where precision is high (H3).
2. B and C-strict protect most against overclaiming but make conjunctive claims nearly unreachable at the SESOI; under B, R5 needs a true effect about 1.5 × SESOI for a 0.94 chance.
3. Every rule keeps the false-positive rate at or below the nominal directional level (≤ 0.004).
4. Whatever is chosen, the public wording of SUPPORTED must say which of the meanings in §3 it carries.

## 5. Decision record (empty)

| Field | Value |
|---|---|
| Rule chosen | — |
| Chosen by | — (no independent operator identified, X2) |
| Date, signature | — |
| External reviewer's view | — (no external review, X3) |

AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED · SECOND-ORDER RSI: NOT SUPPORTED · INDEPENDENT EXTERNAL REPLICATION: NOT ESTABLISHED
