"""How good can any solver be on these tasks? Human-written dynamic-programming solver, measured on the real task generator and Oracle.
Gives a floor for the best possible score (it never returns to a dropped arm). Runs no generated program."""
import sys,random,statistics,functools
sys.dont_write_bytecode=True; sys.path.insert(0,"repo2")
from improver.evaluation_engine import evaluator as E
from concurrent.futures import ProcessPoolExecutor
def prior(dom,k=4000):
    q=[x for i in range(k) for x in E.make_task(dom,"prior","ceil",i).qualities]; h={}
    for x in q: b=round(x*50)/50; h[b]=h.get(b,0)+1
    return [(b,c/len(q)) for b,c in h.items()]
def planner(dom):
    P=prior(dom)
    @functools.lru_cache(None)
    def post(s,f):
        w=[(b,p*b**s*(1-b)**f) for b,p in P]; z=sum(x for _,x in w); return sum(b*x for b,x in w)/z
    @functools.lru_cache(None)
    def V(T,s,f):
        m=post(s,f)
        if T==0: return m,"stop"
        go=lambda a,b:m*V(T-1,a+1,b)[0]+(1-m)*V(T-1,a,b+1)[0]
        o=[(m,"stop"),(go(s,f),"pull")]
        if s or f: p0=post(0,0); o.append((p0*V(T-1,1,0)[0]+(1-p0)*V(T-1,0,1)[0],"next"))
        return max(o)
    return V
def solve(t,V,rng):
    o=E.Oracle(t,rng); order=list(range(t.n)); rng.shuffle(order); i=s=f=0
    while o.used<t.budget:
        a=V(t.budget-o.used,s,f)[1]
        if a=="stop": break
        if a=="next":
            if i+1>=t.n: break
            i+=1; s=f=0
        if o.pull(order[i])>0: s+=1
        else: f+=1
    return t.qualities[order[i]]
def dom(d):
    V=planner(d); T=[E.make_task(d,"ceiling-test","final",i) for i in range(6000)]
    r=[solve(t,V,random.Random(f"{d}{i}")) for i,t in enumerate(T)]
    base={"id":"b","kind":"param","strategy":"epsilon_greedy","epsilon":0.3,"ucb_c":1.0,"prior":0.5,"warmup":1}
    b=[E.solve_task(t,dict(base),3)["quality"] for t in T]
    return d,statistics.fmean(r),statistics.stdev(r)/len(r)**.5,statistics.fmean(b),statistics.fmean(max(t.qualities) for t in T),V(16,0,0)[0]
if __name__=="__main__":
    with ProcessPoolExecutor(3) as ex: R=list(ex.map(dom,E.DOMAINS))
    for d,m,se,b,mx,v in R: print(f"{d:7} planner {m:.4f} (se {se:.4f}, planned {v:.4f})  baseline {b:.4f}  perfect knowledge {mx:.4f}")
    print("average planner %.4f baseline %.4f perfect %.4f"%tuple(statistics.fmean(x[i] for x in R) for i in (1,3,4)))
