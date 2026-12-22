# Pre-freeze peer review, second-check session (2026-12-22, 14:46 to about 15:15 UTC)

NOT BLIND, internal, same AI model family and user (see INDEPENDENCE.md). Reviewed the uncommitted tree on 8bac50e, which was changing during the review. This is not a review of the frozen commit; that needs a new pass.

## Accounting: can be defeated (`attack.py`, output `attack.txt`)
| Attack | Result |
|---|---|
| Lineage over budget, zero, NaN runs; training over T; no training records; retry without a kept ledger | caught |
| Retry with an **empty** failed ledger | **passes** |
| attempts.jsonl deleted, run repeated | **passes** |
| Extra run in another output folder | **passes** |
| Row with zero node operations; row that left half its budget unused | **passes** (the second is not a breach, but is how H was handicapped) |

No local log can exclude hidden runs. What limits their value: a run is determined by source, salt and replicate number, all bound by the grant, so repeating it gives the same ledger. The remaining way to choose a favourable result is to freeze again with a new salt after seeing training. Remedies: derive the training salt from the freeze commit or another value not chosen by the authors; push the freeze before training; put the hash of attempts.jsonl in the pushed announcement; require failed ledgers to have a valid header and chain; state the limit in the protocol.

## Fairness of the arms (`fairness.py`, `fairness_m20.txt`; one short training run, 9 throw-away families, 4 lineages each)
* H uses 50.4% of its budget, one generation. H2 uses 100%, two generations. This confirms the campaign session's finding.
* Every other single-budget arm used 86.8% to 100% with two generations, except M-noDouble: 78.9%, one generation. That was selected by its own search, so it is an outcome and not a handicap. C itself used 94.7%.
* **Open risk, same type as H:** `revert` shrinks an ablated genome only until ONE generation fits. If C runs two generations and a reverted genome costs slightly over 1,648, it silently gets one, and the ablation then measures lost budget instead of the lost edit. It did not occur here. It can occur in the campaign. Remedy: shrink until the ablated genome can run as many generations as C, and report the factor.
* H and H2 received no search compute; their design effort is not counted in solver runs. B is the arm matched on total compute.

## Editor advantage
By reading `meta19.py`: TRANS_SELF, TRANS_MID and TRANS_G0 start from G0 and share salt, development families, T, and seeds that depend on replicate, cycle and stage but not on the arm. Their only difference is the controller. Cycle counts can differ because controllers differ in cost.
Limit: level 2 has a single starting target, G0. "Is G2 better at making G3 than G1 was at making G2" is closer to a transplant that starts from the halfway improver. Suggested as registered, reported contrasts that cannot rescue a failure.

## Statistics (`calib.py`, 4,000 simulations per cell, R = 8 to 24, F = 48)
* Normal, heavy-tailed (t3), noise-only: error at nominal 5% between 2.9% and 5.4%; 95% interval coverage 94.5% to 97.7%.
* Left-skewed (many small gains, some large losses): up to 13.9% at nominal 5%, but at most 4.5% under the 99% rule (R = 8, replicate-dominated). That is above the 0.5% the 99% rule has for normal data.
* **Rare large losses, 5% of replicates: false pass 51% at R = 10 and 29% at R = 24.** Unsolved; confirms the disclosed limit.
* Winner's curse: at a true effect equal to the bar, results that pass overstate it by about 28% at R = 10 and 19% at R = 24; no visible bias from 2 bars up. Estimates just above 0.0035 should be read that way. This applies to fresh held-out data too, because of the pass threshold.
* Selection: the best of 8 useless mechanisms has p < 0.05 in 34% of cases; with Holm and the 99% rule 4.4%.

## Power, with ASSUMED variances (`power2.py`, 1,000 simulations; to be repeated with pilot variances)
| Replicate SD | R | SUPPORTED at 1 / 1.5 / 2 bars | All four quarters at 1 / 1.5 / 2 bars each |
|---|---|---|---|
| 0.002 | 10 | 53% / 98% / 100% | 1% / 90% / 100% |
| 0.002 | 24 | 52% / 100% / 100% | 2% / 95% / 100% |
| 0.005 | 10 | 23% / 55% / 80% | 0% / 6% / 51% |
| 0.005 | 24 | 51% / 94% / 100% | 0% / 75% / 100% |

A plateau in the last quarter passed the four-quarter rule in at most 0.5% of simulations. The rule is therefore strict and correct, but it can only be met if every quarter gains clearly more than the bar.

## Implementations compared
`verdict2.py` against analysis19 + closure19 on 12 random synthetic campaigns: 0 disagreements in estimates, p-values, intervals, decisions and 8 verdicts. This run predates H2 and later rule changes and must be repeated on the frozen commit. Compounding was never positive in those 12, so agreement on a compounding pass is untested.
