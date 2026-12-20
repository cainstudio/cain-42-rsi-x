
def choose_arm(n_arms, budget, pull, rng):
    pulls = [0]*n_arms; wins = [0.0]*n_arms
    alive = list(range(n_arms))
    rounds = max(1, budget // max(1,n_arms))
    for r in range(rounds):
        for i in list(alive):
            if sum(pulls) >= budget: break
            o = pull(i); pulls[i]+=1; wins[i]+=o
        if len(alive) > 1 and sum(pulls) < budget:
            alive.sort(key=lambda i: (wins[i]/pulls[i] if pulls[i] else -1))
            drop = max(1, len(alive)//2)
            alive = alive[drop:]
    if not alive: alive = list(range(n_arms))
    return max(alive, key=lambda i: (wins[i]/pulls[i] if pulls[i] else -1, pulls[i]))
