
def choose_arm(n_arms, budget, pull, rng):
    pulls = [0]*n_arms; wins = [0.0]*n_arms
    tau = 0.551
    while sum(pulls) < budget:
        means = [(wins[i]/pulls[i] if pulls[i] else 0.698) for i in range(n_arms)]
        mx = max(means)
        exps = [math.exp((m-mx)/max(0.01,tau)) for m in means]
        s = sum(exps); probs = [e/s for e in exps]
        r = rng.random(); acc=0.0; i=n_arms-1
        for j,p in enumerate(probs):
            acc += p
            if r <= acc: i=j; break
        o = pull(i); pulls[i]+=1; wins[i]+=o
    return max(range(n_arms), key=lambda i: (wins[i]/pulls[i] if pulls[i] else -1, pulls[i]))
