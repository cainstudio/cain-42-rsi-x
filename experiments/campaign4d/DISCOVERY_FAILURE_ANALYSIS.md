# Discovery Failure Analysis

- C3: selected policy within random range; selection noisy.
- C4 local: guided worse than random on holdout (budget misallocation / noisy halving).
- C4B frozen dev: positive mean but CI crosses zero; cannot claim superiority.
- C4C: failure-conditioned v1 not better than random (N=5). Likely causes: coarse history features, same weak candidate space, small N, noisy evaluator.
No single cause proven; candidate-space limitation + noisy selection remain leading hypotheses.
