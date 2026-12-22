# Rule for the number of replicates (written 2026-12-22 13:38 UTC, before any pilot contrast was computed)

1. From the pilot rows, estimate the replicate variance of C − E (test P3) on band-strata families: s² = max(0, (MS_r − MS_e)/F), with R_pilot − 1 degrees of freedom.
2. Take its one-sided 80% upper confidence limit: s²_U = [(MS_r) · (R_pilot − 1)/χ²_0.20 − MS_e]/F, floored at (0.001)².
3. Choose the smallest R in {10, 12, 16, 20, 24} whose simulated power for P3, at a true effect equal to the smallest effect of interest (0.0035), is at least 0.80 under the strictest Holm step (p < 0.05/3 and the 99% CI above 0).
4. If R = 24 is not enough, use R = 24 and preregister that a null P3 is **inconclusive**, not evidence of no effect.
5. The pilot effect sizes play no part in this choice. The calibration gate is rerun at the chosen R.

## Version 2, 2026-12-22 14:23 UTC, before any pilot row on the new families existed (proposed by the peer session)

* Bar = the larger of 0.0035 and 4% of G0's mean gain in the pilot (primary strata). Choose the smallest R in {10, 12, 16, 20, 24} with detection power of at least 0.80 for P3 at a true effect equal to the bar (upper 80% limit for the replicate SD, as before).
* Detection is not the verdict SUPPORTED, which also needs the estimate to reach the bar. At a true effect equal to the bar that chance is at most about 50% at any R. The chance of the full verdict at 1, 1.5 and 2 times the bar is reported.
* If R = 24 is not enough, R = 24 is used and a null P3 is inconclusive.

Before any pilot row existed, C − H joined the primary family at the user's demand, so the strictest Holm step is 0.05/4.

Before any pilot arm was scored, C − H2 and C − H3 joined as well (final audit, `engineering/FAILURES.md` D9, D11). The strictest Holm step is therefore 0.05/6; `power.py` reads the family size from `prereg.json`.

## Version 3, 2026-12-22 15:44 UTC, before any pilot arm was scored (requested by the reviewer)

The rule is unchanged. The condition that decides R (upper 80% SD, effect equal to the bar) is simulated 20,000 times instead of 1,000, so that simulation error (now below 0.003) does not decide R. The first R whose estimate is at least 0.80 is used, also when it is close.
