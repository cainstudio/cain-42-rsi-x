"""Governed comparison of the two engines on fresh lineages. Real run_generation, real ledger, real sandbox."""
import sys,os,json,time,statistics,math,io,contextlib
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
sys.dont_write_bytecode=True; REPO=str(Path(__file__).parent/"repo"); sys.path.insert(0,REPO); os.chdir(REPO)
import run_rsix as RR
from improver.evaluation_engine import evaluator as E
OUT=Path(sys.argv[3]); GENS=int(sys.argv[2])
def one(a):
    eng,L=a; t0=time.time(); o=OUT/f"{eng}_{L}"
    if (o/"summary.json").exists(): return json.loads((o/"summary.json").read_text())
    with contextlib.redirect_stdout(io.StringIO()): gov=RR.open_governance(o,"local-dev")
    m,p=dict(RR.BASELINE_MECHANISM),RR.baseline_policy(); RR.start_lineage(gov,m,p)
    fresh=E.make_task_suite(f"eval2031|{L}","final",100); q=[]; ad=[]
    def truth(m):
        r=E.require_authorized(E.evaluate_mechanism({**m},fresh,[11],governance=gov,policy=p)); assert not r["n_failures"]; return r["mean_quality"]
    q.append(truth(m))
    for g in range(1,GENS+1):
        r=RR.run_generation(g,m,p,f"eval2031-{L}",o,[0,1,2,3,4],[0,1],governance=gov,engine=eng); ch=r["mechanism"]["id"]!=m["id"]
        m,p=r["mechanism"],r["policy"]; ad.append(ch); q.append(truth(m) if ch else q[-1])
    s={"engine":eng,"lineage":L,"quality":q,"adopted":ad,"seconds":time.time()-t0}; (o/"summary.json").write_text(json.dumps(s)); return s
if __name__=="__main__":
    a,b=map(int,sys.argv[1].split("-"))
    with ProcessPoolExecutor(5) as ex: R=list(ex.map(one,[(e,L) for L in range(a,b) for e in ("legacy","race")]))
    for s in R[:4]: print(s["engine"],s["lineage"],[round(x,3) for x in s["quality"]],s["adopted"],round(s["seconds"]))
