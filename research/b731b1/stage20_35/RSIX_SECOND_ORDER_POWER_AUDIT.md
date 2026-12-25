# RSIX Second-Order Power Audit

Status: DRAFT RESEARCH ARTIFACT (read-only reanalysis of existing evidence; no new campaigns run)
Date: 2026-12-25
Author: session (automated analysis)
Scope commit (evidence source): db1ed59be0bcd354fc8a334caa2c382a80d37433 (research/b731b1)
AGI NOT ESTABLISHED. RSI EXPERIMENTAL. LEVEL E NOT ESTABLISHED. INDEPENDENT EXTERNAL REPLICATIONS: 0.

## 1. Question
Was the campaign2 confirmatory second-order experiment adequately powered to detect a scientifically meaningful improvement of the selected improver policy (G7) over the frozen G0 policy?

## 2. Source artifacts (read-only; not modified)
- `experiments/campaign2/second_order_campaign2.json` (confirmatory result, 30 paired episodes)
- `experiments/campaign2/preregistration_campaign2.json` (campaign2 preregistration)
- `experiments/campaign2/compounding_g0_g10.json` (G0-G10 sealed quality)
- `experiments/second_order/g0_vs_g5_policy_yield.json` (earlier pilot, n=10)
- `research/b731b1/so2/PREREGISTRATION.md` (planned higher-power SO2 design, N=2000)
- `improver/evaluation_engine/evaluator.py:evaluate_policy` (metric definition)
- Machine-readable reanalysis: `research/b731b1/stage20_35/power_audit.json`

## 3. What the original protocol measured
- Design: paired comparison, selected policy G7 vs frozen G0, 30 meta-episodes, equal discovery budget (24). Preregistered decision rule: "Second-order SUPPORTED only if delta>0 and 95% bootstrap CI lower bound > 0. Otherwise INCONCLUSIVE/NOT SUPPORTED."
- Metric (as implemented): `discovery_yield = evaluate_policy(...).improvement` = (best dev-suite mechanism score found by policy) − (incumbent baseline score), where selection happens on the same dev tasks/selection seed (`evaluate_policy`, evaluator.py). This is an **in-sample** discovery metric.
- Critical metric-validity note (from SO2 dev findings recorded in `research/b731b1/so2/PREREGISTRATION.md`, development-only): in-sample yield ~0.19 but validated held-out yield ~0.06; correlation ~0.15–0.21 (400 dev episodes). Campaign2 used the in-sample yield metric; this inflates/Noises the signal as a proxy for real mechanism-discovery capability.

## 4. Observed result (frozen artifact)
- G0 mean yield: 0.188184 (SD 0.091900)
- G7 mean yield: 0.193430 (SD 0.082643)
- Paired delta (G7-G0): 0.005247 (SD 0.074030, SE 0.013516, n=30)
- 95% bootstrap CI (artifact): [-0.020551, 0.030868]
- 95% bootstrap CI (reproduced, deterministic seed=20261218, B=20000): [-0.021325, 0.030830]
- One-sided p (artifact): 0.332; normal-approx reproduction: 0.3489
- Verdict per prereg: **INCONCLUSIVE/NOT SUPPORTED**.

## 5. Power audit (post-hoc diagnostic; normal approximation, paired mean difference)
Parameters: alpha=0.05 one-sided, observed SD_diff=0.074030, n=30, baseline mean=0.188184.

### 5.1 Minimum detectable effect (MDE)
| Power | MDE (absolute) | MDE (% of G0 mean) |
|---:|---:|---:|
| 80% (one-sided) | 0.033609 | 17.86% |
| 90% (one-sided) | 0.039556 | 21.02% |
| 80% (two-sided) | 0.037866 | 20.12% |
| 90% (two-sided) | 0.043813 | 23.28% |

**Finding:** The study could reliably detect only effects >= ~0.034 absolute (~17.9% relative) at 80% power. The observed effect (0.00525, 2.8% relative) is ~6.4x below the MDE.

### 5.2 Sample size required for the observed effect
To detect delta=0.005247 (observed): n≈1231 (80%, one-sided), n≈1706 (90%). This confirms the study was severely underpowered for an effect of the observed magnitude.

### 5.3 Sample size for candidate "meaningful" effects
| Candidate effect | Absolute | Relative to G0 | n (80%, 1-sided) | n (90%, 1-sided) |
|---|---:|---:|---:|---:|
| 1pct_relative | 0.00188 | 1.00% | 9569 | 13255 |
| 5pct_relative | 0.00941 | 5.00% | 383 | 531 |
| 10pct_relative | 0.01882 | 10.00% | 96 | 133 |
| 20pct_relative | 0.03764 | 20.00% | 24 | 34 |
| absolute_0.01 | 0.01000 | 5.31% | 339 | 470 |
| absolute_0.02 | 0.02000 | 10.63% | 85 | 118 |
| absolute_0.03 | 0.03000 | 15.94% | 38 | 53 |
| absolute_0.05 | 0.05000 | 26.57% | 14 | 19 |

## 6. Answers to Phase 1 questions (evidence-bounded)

1. **Adequately powered?** No for the observed effect and for small/medium meaningful effects. Adequate only for very large effects (>=~18% relative).
2. **Minimum detectable effect (original protocol, n=30):** ~0.0336 absolute (~17.9% relative) at 80% power, one-sided alpha=0.05.
3. **Sample size required:** ~96 episodes for a 10% relative effect; ~383 for 5%; ~1231 for the observed 2.8% effect (80% power, one-sided). The SO2 prereg (`research/b731b1/so2/PREREGISTRATION.md`) planned N=2000 paired episodes with a validated metric — that design is directionally appropriate for power but was not the campaign2 confirmatory design.
4. **What explains inconclusive result?** Primary: **insufficient power** (n=30 vs MDE). Secondary (critical): **metric validity** — in-sample yield is weakly correlated with validated hold-out yield (dev correlation 0.15–0.21) and inflated; campaign2 measured the noisy in-sample proxy, not validated discovery capability. Tertiary: high variance (SD_diff 0.074 vs mean diff 0.00525). Task selection/policy sensitivity also contribute (selection scores G0-G10 clustered 0.163–0.302).
5. **Does current yield metric measure improved discovery capability?** Partially and poorly. It measures in-sample dev-suite improvement under one selection seed; it does NOT measure held-out validated mechanism gain. Per dev findings it overstates yield and correlates weakly with validated yield. It is a screening metric, not a confirmatory capability metric.
6. **Is G1→G10 plateau a genuine ceiling or representation limitation?** Evidence leans to **search/policy representation + evaluation-signal limitation**, not a proven task ceiling. G0→G1 gained +0.1064, G1→G9 gained +0.0000 (exact flatline), G9→G10 +0.0075. The improver explores a small human-authored policy knob space (discovery_budget, invention_quota, accept_margin, selector weights etc., see policy_improver) over a synthetic best-arm harness; plateau is consistent with exhausted knob space / insensitive objective. A genuine ceiling cannot be concluded without a richer search representation and a validated metric.

## 7. Limitations
- Raw data available is 30 paired yields per arm (JSON). No per-task/per-seed traces for campaign2; no missing data manufactured.
- Post-hoc power uses observed SD; true SD unknown.
- Normal approximation; bootstrap reproduced with deterministic seed (original seed not recorded).
- No new experiments executed.

## 8. Conclusion
The campaign2 confirmatory second-order result is **inconclusive primarily due to underpowering and secondarily due to metric invalidity (in-sample proxy)**. The observed effect is small (+0.00525) relative to noise (SD 0.074). A properly powered confirmatory test requires (a) a validated held-out yield metric, (b) pre-registered N sized to a justified minimum meaningful effect (>= ~200-400 episodes for 5-10% relative effects under observed variance), (c) frozen protocol hash and governance authorization. This does not establish RSI; it establishes that the current confirmatory design cannot distinguish "no effect" from "small real effect".
