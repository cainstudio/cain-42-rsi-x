def choose_arm(n_arms, budget, pull, rng):
    pulls = [0] * n_arms
    wins = [-0.1035] * n_arms
    t = 2
    while sum(pulls) < budget:
        t += 2
        eps = 0.75 / (1.0 + 0.492 * t)
        if rng.random() < eps:
            i = rng.randrange(n_arms)
        else:
            i = max(range(n_arms), key=lambda j: wins[j] / pulls[j] if pulls[j] else 0.768)
        o = pull(i)
        pulls[i] += 1
        wins[i] += o
    return max(range(n_arms), key=lambda i: (wins[i] / pulls[i] if pulls[i] else -1, pulls[i]))