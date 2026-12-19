# SO2 Power Analysis (from C4 raw variance)

**Status:** Computed before SO2 data generation.

Source variance: `experiments/c4_second_order_confirmatory/results.json`, paired per-episode **validation-gain** differences (not in-sample yield), n=30 pairs.

| Paired comparison | C4 mean | C4 paired SD |
|---|---:|---:|
| selected - frozen G0 | -0.022405 | 0.115681 |
| selected - random | +0.073883 | 0.092692 |
| selected - no-change | +0.020928 | 0.130565 |

Design inputs:
- Conservative paired SD = max above = **0.1305654051** (selected vs no-change).
- Family-wise alpha = 0.05 over m=3 co-primary comparisons.
- Holm first-comparison threshold = 0.05/3 = **0.0166667** (used conservatively for planning).
- Two-sided z at alpha 0.0166667 = **2.3939798**.
- Power = **0.80**, z = **0.8416212**.
- Minimum detectable effect (preregistered) = **+0.05** absolute validated yield (5 percentage points of mean quality).

Formula:

```text
N = ceil(((z_(1-alpha/2) + z_power) * SD / MDE)^2)
  = ceil(((2.3939798 + 0.8416212) * 0.1305654051 / 0.05)^2)
  = 72 paired episodes per group
```

Therefore SO2 is preregistered at **N=72** paired episodes per group. For reference, MDE=+0.04 would require N=112 and MDE=+0.03 would require N=199; those are not used here.

This is a planning calculation from C4 variance, not a claim about the true effect size. If the observed effect is smaller than +0.05, the study may be underpowered and an inconclusive result must be reported as such.

Reproduce with:

```bash
python3 experiments/so2_validated_confirmatory/power_analysis.py
```
