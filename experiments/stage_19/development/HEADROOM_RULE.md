# Rule for choosing task families (written 2026-12-22 14:13 UTC, before any screen data)

Reason: on the first development set four times the compute buys only +0.0044 ± 0.0007, so no improver could show an effect of 0.0035 through better improvement.
Rule, proposed by the peer session: keep a family type if G0 with 16 times the lineage budget beats G0 with the normal budget by at least 0.0175 (five times the smallest effect of interest) and the 99% CI lies above that. Only G0 is run, so the rule cannot favour the self-improving arm over the frozen one.
Only bandit-type families are screened. Bin packing and job dispatch stay held out for the transfer test. The smallest effect of interest stays 0.0035.

**What happens next was fixed at 14:16 UTC, when 2 of 11 types were known (both dropped):** 4 or more passing types at 3,296 runs: development and T1–T4 families are built from them. 1 to 3: those types are used and every claim states the narrower scope. None: the current families are kept and the protocol says in advance that P3 has little chance. No second screen, no relaxed rule.
