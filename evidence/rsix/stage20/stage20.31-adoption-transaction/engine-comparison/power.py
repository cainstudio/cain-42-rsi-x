"""Can the 60-task adoption gate see the gains that are left? Two human-written solvers with a known small true difference
(planner with K=1 against K=3), scored with independent noise (as now) and with shared noise (same reward for the same arm and pull number)."""
import sys,random,statistics,hashlib,math
from ceiling2 import planner,E
from concurrent.futures import ProcessPoolExecutor
class Shared(E.Oracle):
    def __init__(s,t,key): super().__init__(t,None); s.key=key; s.n={}
    def pull(s,arm):
        k=s.n[arm]=s.n.get(arm,0)+1; s.rng=random.Random(f"{s.key}|{arm}|{k}"); return super().pull(arm)
def solve(t,o,rng,V,post,K):
    fresh=list(range(t.n)); rng.shuffle(fresh); known={}; kept=[]
    while o.used<t.budget:
        a=V(t.budget-o.used,tuple(known[x] for x in kept))[1]
        if a is None: break
        x=next((x for x in kept if known[x]==a),None) if a!=(0,0) else (fresh.pop() if fresh else None)
        if x is None: break
        s,f=known.get(x,(0,0)); w=o.pull(x)>0; known[x]=(s+w,f+(not w)); kept=sorted(kept+([x] if x not in kept else []),key=lambda y:(-post(known[y]),known[y]))[:K]
    return t.qualities[max(kept,key=lambda y:post(known[y])) if kept else fresh[-1]]
def dom(d):
    P={K:planner(d,K) for K in (1,3)}; out={"independent":[],"shared":[]}
    for i in range(6000):
        t=E.make_task(d,"power","final",i)
        out["independent"].append(solve(t,E.Oracle(t,random.Random(f"a{d}{i}")),random.Random(f"c{d}{i}"),*P[3][:2],3)-solve(t,E.Oracle(t,random.Random(f"b{d}{i}")),random.Random(f"e{d}{i}"),*P[1][:2],1))
        out["shared"].append(solve(t,Shared(t,f"s{d}{i}"),random.Random(f"o{d}{i}"),*P[3][:2],3)-solve(t,Shared(t,f"s{d}{i}"),random.Random(f"o{d}{i}"),*P[1][:2],1))
    return out
if __name__=="__main__":
    with ProcessPoolExecutor(3) as ex: R=list(ex.map(dom,E.DOMAINS))
    Phi=lambda z:.5*(1+math.erf(z/2**.5))
    for m in ("independent","shared"):
        x=[v for r in R for v in r[m]]; mu,sd=statistics.fmean(x),statistics.stdev(x); w=[r[m] for r in R]; rng=random.Random(1); hit=0
        for _ in range(4000):
            s=[v for a in w for v in rng.sample(a,20)]; hit+=statistics.fmean(s)-1.645*statistics.stdev(s)/60**.5>0
        print(f"{m:12} true gain {mu:.4f} sd of one task {sd:.3f} | 60-task gate notices it {hit/4000:.1%} | smallest gain seen 80% of the time {2.486*sd/60**.5:.3f} | tasks needed for this gain {(2.486*sd/mu)**2:.0f}")
