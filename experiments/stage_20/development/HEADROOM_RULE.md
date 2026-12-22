# Rule for choosing task families (written 2026-12-22 14:13 UTC, before any screen data)

Reason: on the first development set four times the compute buys only +0.0044 ± 0.0007, so no improver could show an effect of 0.0035 through better improvement.
Rule, proposed by the peer session: keep a family type if G0 with 16 times the lineage budget beats G0 with the normal budget by at least 0.0175 (five times the smallest effect of interest) and the 99% CI lies above that. Only G0 is run, so the rule cannot favour the self-improving arm over the frozen one.
Only bandit-type families are screened. Bin packing and job dispatch stay held out for the transfer test. The smallest effect of interest stays 0.0035.

**What happens next was fixed at 14:16 UTC, when 2 of 11 types were known (both dropped):** 4 or more passing types at 3,296 runs: development and T1–T4 families are built from them. 1 to 3: those types are used and every claim states the narrower scope. None: the current families are kept and the protocol says in advance that P3 has little chance. No second screen, no relaxed rule.

**Result (14:23 UTC): 1 of 11 types passes**, wearing arms scored on mean reward: +0.0790 ± 0.0089, 99% CI [+0.0528, +0.1052]. The other ten lie between +0.0019 and +0.0152. Data: `independent/second_validation/results/elasticity_run1.json`. As fixed above, development families and the primary strata T1–T3 (near, larger, shifted horizon) hold only this type, and **every claim about P1–P3 is limited to it**. T4 holds other reward structures and T5 different problems; both test transfer only. "Drop" means little headroom by this measure, not that improvement is impossible.

**Correction (2026-12-22, before the freeze, found by the peer session and the code-blind reader):** "wearing arms scored on mean reward" misdescribes the type. Only the reward shown to the solver fades with use; the score is the mean true quality of the pulled options, which never changes. The screen and its numbers are unaffected. The mismatch between feedback and score may be the reason why this type has headroom; that was not tested.
