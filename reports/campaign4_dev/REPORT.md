# Campaign 4 DEV Pilot Report

**AGI: NOT ESTABLISHED. RSI: EXPERIMENTAL. FULL RSI: NOT ESTABLISHED.**

Procedural comparison (matched budget): guided policy discovery vs random policy discovery over same policy space.

- Trials (paired): 6
- Budget/procedure: 10 episode-evals (n_candidates=6, screen=1, finalist_k=2, full=2, base_full=2)
- Budget matched all: True
- Guided confirm mean: 0.1701
- Random confirm mean: 0.1227
- Base confirm mean: 0.1822
- Paired delta (guided-random): +0.0474 (95% CI [0.0083, 0.0906], one-sided p=0.0067)
- Wins (guided/random/tie): 4/2/0
- Conclusion: **DEV_SIGNAL_GUIDED_BETTER**

## Limits
- Underpowered dev pilot (N=6). Not confirmatory, not promotion.
- Guided heuristics are human-authored (adaptive knob credit/diversity/screening), not autonomously invented.
- Synthetic task family only; no unseen-family transfer proof here.
- Confirms only procedure-level dev signal; Campaign 3 random-null problem remains the bar for confirmatory Campaign 4.
