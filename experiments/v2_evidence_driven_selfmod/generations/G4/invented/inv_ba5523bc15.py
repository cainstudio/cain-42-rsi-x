
def choose_arm(n_arms, budget, pull, rng):
    pulls = [0]*n_arms; wins = [0.0]*n_arms; sq=[0.0]*n_arms
    for i in range(n_arms):
        if sum(pulls) >= budget: break
        o = pull(i); pulls[i]+=1; wins[i]+=o; sq[i]+=o*o
    while sum(pulls) < budget:
        t = sum(pulls)
        def sc(i):
            m = wins[i]/pulls[i]
            v = (sq[i]/pulls[i]) - m*m + math.sqrt(2*math.log(max(2,t))/pulls[i])
            return m + 1.429 * math.sqrt(max(0.0,v) * math.log(max(2,t))/pulls[i])
        i = max(range(n_arms), key=sc)
        o = pull(i); pulls[i]+=1; wins[i]+=o; sq[i]+=o*o
    return max(range(n_arms), key=lambda i: (wins[i]/pulls[i] if pulls[i] else -1, pulls[i]))
