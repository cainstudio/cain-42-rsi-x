"""Ceiling with memory: optimal planning when the solver may go back to any of the best K arms seen (K=1,2,3), arms treated as independent draws.
If the value stops growing with K, the value is close to the true optimum of that model. Simulated on the same 6000 fresh tasks per domain."""
import sys,random,statistics,functools
sys.dont_write_bytecode=True; sys.setrecursionlimit(10000)
from ceiling import prior,E
from concurrent.futures import ProcessPoolExecutor
def planner(dom,K):
    P=prior(dom)
    @functools.lru_cache(None)
    def post(a):
        s,f=a; w=[(b,p*b**s*(1-b)**f) for b,p in P]; z=sum(x for _,x in w); return sum(b*x for b,x in w)/z
    def keep(arms): return tuple(sorted(arms,key=lambda a:(-post(a),a))[:K])
    @functools.lru_cache(None)
    def V(T,arms):
        best=max([post(a) for a in arms]+[post((0,0))])
        if T==0: return best,None
        o=[(best,None)]
        for j,a in enumerate(arms+((0,0),)):
            if a in arms[:j]: continue
            rest=arms[:j]+arms[j+1:] if j<len(arms) else arms; m=post(a)
            o.append((m*V(T-1,keep(rest+((a[0]+1,a[1]),)))[0]+(1-m)*V(T-1,keep(rest+((a[0],a[1]+1),)))[0],a))
        return max(o,key=lambda x:x[0])
    return V,post,keep
def run(z):
    d,K=z; V,post,keep=planner(d,K); r=[]
    for i in range(6000):
        t=E.make_task(d,"ceiling-test","final",i); rng=random.Random(f"{d}{i}"); o=E.Oracle(t,rng); fresh=list(range(t.n)); rng.shuffle(fresh); known={}
        kept=[]
        while o.used<t.budget:
            arms=tuple(known[x] for x in kept); a=V(t.budget-o.used,arms)[1]
            if a is None: break
            x=next((x for x in kept if known[x]==a),None) if a!=(0,0) else (fresh.pop() if fresh else None)
            if x is None: break
            s,f=known.get(x,(0,0)); w=o.pull(x)>0; known[x]=(s+w,f+(not w)); pool=kept+([x] if x not in kept else [])
            kept=sorted(pool,key=lambda y:(-post(known[y]),known[y]))[:K]
        c=max(kept,key=lambda y:post(known[y])) if kept else fresh[-1]
        if fresh and kept and post((0,0))>post(known[c]): c=fresh[-1]
        r.append(t.qualities[c])
    return d,K,V(16,())[0],statistics.fmean(r),statistics.stdev(r)/len(r)**.5
if __name__=="__main__":
    ks=[int(x) for x in sys.argv[1].split(",")]
    with ProcessPoolExecutor(4) as ex: R=list(ex.map(run,[(d,k) for k in ks for d in E.DOMAINS]))
    for k in ks:
        x=[r for r in R if r[1]==k]; print("K",k,[(r[0],round(r[2],4),round(r[3],4)) for r in x],"average planned %.4f simulated %.4f se %.4f"%(statistics.fmean(r[2] for r in x),statistics.fmean(r[3] for r in x),sum(r[4]**2 for r in x)**.5/3))
