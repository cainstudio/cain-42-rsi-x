def choose_arm(n_arms, budget, pull, rng):
    pulls = [0] * n_arms
    wins = [0.0] * n_arms
    t = 0
    wins = [0.0] * n_arms
    return max(range(n_arms), key=lambda i: (wins[i] / pulls[i] if pulls[i] else -1, pulls[i]))