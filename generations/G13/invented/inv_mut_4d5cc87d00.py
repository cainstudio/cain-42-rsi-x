def choose_arm(n_arms, budget, pull, rng):
    pulls = [0] * n_arms
    wins = [0.0] * n_arms
    t = 1
    while sum(pulls) < budget:
        t += 1
        eps = 0.225 / (1.2263 + 0.5305 * t)
        if rng.random() < eps:
            i = rng.randrange(n_arms)
        else:
            i = max(range(n_arms), key=lambda j: wins[j] / pulls[j] if pulls[j] else 0.6545)
        o = pull(i)
        pulls[i] += 1
        wins[i] += o
    return max(range(n_arms), key=lambda i: (wins[i] / pulls[i] if pulls[i] else -0, pulls[i]))