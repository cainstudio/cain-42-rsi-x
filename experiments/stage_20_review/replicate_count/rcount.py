"""Replicate count from pilot rows by development/REPLICATE_RULE.md version 2. Written 2026-12-22 15:45 UTC, before any pilot score existed. NOT BLIND (author read power.py). numpy, scipy; no campaign code.
usage: rcount.py PREREG ROWS OUT.json"""
import json,sys,collections,hashlib; import numpy as np; from scipy import stats
C=json.load(open(sys.argv[1])); fam={}; cell=collections.defaultdict(list)
for l in open(sys.argv[2]):
    r=json.loads(l)
    if isinstance(r,dict): fam[r['family']['name']]=r['stratum']
    else: cell[r[0],r[1],r[2]].append(r[4])
F=[f for f,s in fam.items() if s in C['strata'][:3]]; reps=sorted({k[1] for k in cell if k[0]=='C'}); arms={k[0] for k in cell}; g=lambda a,r,f: np.mean(cell[a,None if a in C['shared_arms'] else r,f])
def comp(a,b):
    D=np.array([[g(a,r,f)-g(b,r,f) for f in F] for r in reps]); R,n=D.shape; m=D.mean(); a_=n*D.mean(1).var(ddof=1); c=R*D.mean(0).var(ddof=1); e=((D-D.mean(1)[:,None]-D.mean(0)+m)**2).sum()/((R-1)*(n-1)); u=a_*(R-1)/stats.chi2.ppf(.2,R-1)
    return dict(diff=float(m),sd_rep=max(0,(a_-e)/n)**.5,sd_rep_upper80=max(1e-6,(u-e)/n)**.5,sd_fam=max(0,(c-e)/R)**.5,sd_cell=float(e**.5),per_replicate=D.mean(1).tolist())
h=len(C['families_of_tests']['primary']); G0=float(np.mean([g('A',None,f) for f in F])); bar=max(C['sesoi'],C['sesoi_relative_P3']*G0); N=200000
def power(sr,sf,sc,R,mu,seed,n=48):
    q=np.random.default_rng([seed,R]); a=(sc**2+n*sr**2)*q.chisquare(R-1,N)/(R-1); b=(sc**2+R*sf**2)*q.chisquare(n-1,N)/(n-1); e=sc**2*q.chisquare((R-1)*(n-1),N)/((R-1)*(n-1)); m=mu+q.standard_normal(N)*(sr**2/R+sf**2/n+sc**2/R/n)**.5
    v=a+b-e; t=np.maximum(a,b); fb=v<=t; df=np.where(fb,np.where(a>=b,R-1,n-1),np.maximum(1,v**2/(a**2/(R-1)+b**2/(n-1)+e**2/((R-1)*(n-1))))); se=(np.where(fb,t,v)/(R*n))**.5; ok=(stats.t.sf(m/se,df)<C['alpha']/h)&(m>stats.t.ppf(.995,df)*se); return float(ok.mean()),float((ok&(m>=bar)).mean())
K={}
for x,y in (('C','A'),('C','E'),('C','H'),('C','H2'),('C','H3'),('C','B'),('TM','T0'),('TS','TM')):
    if x in arms and y in arms: K[f'{x}-{y}']=comp(x,y)
v=K['C-E']; T={}
for R in (10,12,16,20,24):
    T[R]={lab:{str(k):power(s,v['sd_fam'],v['sd_cell'],R,k*bar,int(k*10)) for k in (1,1.5,2)} for lab,s in (('upper80',v['sd_rep_upper80']),('point',max(.001,v['sd_rep'])))}
ok=[R for R in T if T[R]['upper80']['1'][0]>=.8]; o=dict(rows_sha256=hashlib.sha256(open(sys.argv[2],'rb').read()).hexdigest(),pilot_replicates=len(reps),families=len(F),lineages=len(next(iter(cell.values()))),primary_tests=h,G0_mean=G0,bar=bar,components=K,power_detect_and_supported=T,chosen_R=min(ok) if ok else 24,null_P3_inconclusive=not ok)
json.dump(o,open(sys.argv[3],'w'),indent=1); print('bar %.5f'%bar,'P3 sd rep %.5f upper80 %.5f fam %.5f cell %.5f'%(v['sd_rep'],v['sd_rep_upper80'],v['sd_fam'],v['sd_cell'])); [print(R,{l:{k:tuple(round(z,3) for z in p) for k,p in q.items()} for l,q in T[R].items()}) for R in T]; print('chosen R',o['chosen_R'],'| null P3 inconclusive:',o['null_P3_inconclusive'])
