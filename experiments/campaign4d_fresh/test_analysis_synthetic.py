"""Synthetic known-answer sanity test for analysis pipeline. NOT scientific evidence."""
import json, random

def mean(xs): return sum(xs)/len(xs)
def paired_bootstrap_ci(diffs,n=4000,alpha=0.05,seed=0):
    r=random.Random(seed); m=mean(diffs); sams=[]
    for _ in range(n): sams.append(mean([r.choice(diffs) for _ in diffs]))
    sams.sort(); lo=sams[int(alpha/2*n)]; hi=sams[int((1-alpha/2)*n)-1]
    p_one=sum(1 for v in sams if v<=0)/len(sams)
    return m,lo,hi,p_one

# known positive effect (should detect)
rng=random.Random(1)
diffs=[rng.gauss(0.05,0.06) for _ in range(80)]
m,lo,hi,p=paired_bootstrap_ci(diffs,seed=2)
assert m>0.02 and lo>0, ('positive case failed',m,lo,hi)

# known null around zero (should not show strong positive lower bound above MDE)
rng=random.Random(42)
diffs0=[rng.gauss(0.0,0.06) for _ in range(80)]
m0,lo0,hi0,p0=paired_bootstrap_ci(diffs0,seed=3)
assert lo0 < 0.02, ('null case unexpectedly cleared MDE',m0,lo0,hi0)

# known negative
diffs_neg=[rng.gauss(-0.03,0.06) for _ in range(80)]
mN,loN,hiN,pN=paired_bootstrap_ci(diffs_neg,seed=4)
assert hiN < 0.02

print(json.dumps({'ok':True,
 'positive_case':{'mean':m,'ci95_lo':lo,'ci95_hi':hi,'p_one_sided':p},
 'null_case':{'mean':m0,'ci95_lo':lo0,'ci95_hi':hi0,'p_one_sided':p0},
 'negative_case':{'mean':mN,'ci95_lo':loN,'ci95_hi':hiN,'p_one_sided':pN}}))
