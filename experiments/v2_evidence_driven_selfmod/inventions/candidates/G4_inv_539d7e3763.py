
def choose_arm(n_arms, budget, pull, rng):
    pulls = [0]*n_arms; wins = [0.0]*n_arms
    explore = min(budget, max(n_arms, 1*n_arms))
    for i in range(n_arms):
        if sum(pulls) >= explore: break
        o = pull(i); pulls[i]+=1; wins[i]+=o
    while sum(pulls) < explore:
        i = rng.randrange(n_arms)
        o = pull(i); pulls[i]+=1; wins[i]+=o
    while sum(pulls) < budget:
        total=sum(pulls)
        i = max(range(n_arms), key=lambda j: (wins[j]/pulls[j] if pulls[j] else 0) + 1.614*math.sqrt(math.log(max(1,total))/max(1,pulls[j])))
        o = pull(i); pulls[i]+=1; wins[i]+=o
    return max(range(n_arms), key=lambda i: (wins[i]/pulls[i] if pulls[i] else -1, pulls[i]))
