import json,glob,statistics as S,math
R={}
for f in glob.glob("main/*/summary.json"): s=json.load(open(f)); R[s["engine"],s["lineage"]]=s
n=24; T=2.0687; assert len(R)==48
def ci(d): m=S.fmean(d); h=T*S.stdev(d)/math.sqrt(len(d)); return "%.4f [%.4f, %.4f]"%(m,m-h,m+h)
for e in ("legacy","race"):
    q=[R[e,L]["quality"] for L in range(n)]; a=[R[e,L]["adopted"] for L in range(n)]
    st=[(x[g+1]-x[g]) for x,y in zip(q,a) for g in range(6) if y[g]]
    first=[next((x[g+1]-x[g] for g in range(6) if y[g]),None) for x,y in zip(q,a)]
    print(e,"mean quality G0..G6",[round(S.fmean(x[g] for x in q),4) for g in range(7)],"sd at G6 %.4f min %.3f max %.3f"%(S.stdev(x[-1] for x in q),min(x[-1] for x in q),max(x[-1] for x in q)))
    print("   adoptions",len(st),"of which lowered fresh quality",sum(d<0 for d in st),"| lineages with 2+ adoptions that raised it",sum(sum(1 for g in range(6) if y[g] and x[g+1]>x[g])>=2 for x,y in zip(q,a)),"| no adoption",sum(not any(y) for y in a),"| adoptions per generation",[sum(y[g] for y in a) for g in range(6)],"| mean s per lineage",round(S.fmean(R[e,L]["seconds"] for L in range(n))))
for g in (1,2,3,6): print("race - legacy at G%d"%g,ci([R["race",L]["quality"][g]-R["legacy",L]["quality"][g] for L in range(n)]))
for e in ("legacy","race"): print(e,"G6-G1",ci([R[e,L]["quality"][6]-R[e,L]["quality"][1] for L in range(n)]))
