import sys, os, json, time, collections, hashlib, threading
from pathlib import Path
D=Path(sys.argv[1]).resolve(); T=int(sys.argv[2]); O=Path(sys.argv[3]); sys.path[:0]=[str(D),str(D/"src"),str(D/"beacon")]
import tempfile; os.environ["STAGE19_BUILD"]=tempfile.mkdtemp(prefix="probe-")
import families19 as F, lib19 as X, meta19, control19
E=[]; lk=threading.Lock(); r0,t0=X.run,X.truth
def run(g,j,s=()):
    a=time.time(); r=r0(g,j,s); E.append(("run",len(j),sum(x[2] for x in j),sum(x[3] for x in j),time.time()-a,sum(z.runs for z in r))); return r
def truth(f,k,n,p):
    a=time.time(); r=t0(f,k,n,p)
    with lk: E.append(("truth",1,0,n,time.time()-a,0))
    return r
X.run,X.truth=run,truth
class Led(meta19.Ledger):
    def reserve(s,n): E.append(("reserve",n)); super().reserve(n)
C=json.loads((D/"prereg.json").read_text()); led=Led(O,10**10,{"rep":0,"test":True}); t=time.time()
meta19.train_replicate(0,T,F.dev_families(),led,"probe-salt",mechanisms=False,report=lambda o:None); a=time.time()-t; control19.nonmeta(0,T,F.dev_families(),led,"probe-salt"); print(f"T={T}: lineages {a:.1f}s, control {time.time()-t-a:.1f}s")
P=collections.Counter(); n=0; cur=None
def flush():
    if cur: P[(tuple(sorted(cur["k"].items())), round((cur["b"]+cur["t"])/cur["n"],4), round((cur["b"]+2*cur["t"])/cur["n"],4))]+=1
for e in E:
    if e[0]=="reserve": flush(); cur={"n":e[1],"k":collections.Counter(),"b":0,"t":0}
    else: cur["k"][e[0]]+=1; cur["b"]+=e[2]; cur["t"]+=e[3]
flush()
print("per approval: (engine calls), (budget+truth)/approved, (budget+2*truth)/approved, how often")
for k,v in P.most_common(12): print(k,v)
print("calls",collections.Counter(e[0] for e in E),"ledger sha",hashlib.sha256(O.read_bytes()).hexdigest()[:16])
