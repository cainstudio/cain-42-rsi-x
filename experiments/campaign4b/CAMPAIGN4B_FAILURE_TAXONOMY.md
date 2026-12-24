# Campaign 4B Failure Taxonomy

- **WINNERS_CURSE**: screen mean >> holdout mean for selected candidate.
- **FALSE_PROMOTION**: candidate passes screen/selection but fails vs baseline on fresh holdout.
- **INSUFFICIENT_EVIDENCE**: gate cannot support promotion decision.
- **RANDOM_DOMINANCE**: guided/reliability procedure loses to matched random search.
- **BASELINE_FAILURE**: procedure beats random but not frozen baseline.
- **TRANSFER_FAILURE**: improvement fails on unseen task family (not tested in this dev run).
- **SEED_INSTABILITY**: result flips across independent trials/seeds.
