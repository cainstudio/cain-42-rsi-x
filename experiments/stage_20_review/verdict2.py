"""Second derivation of every contrast and verdict. NOT BLIND: its author had read analysis19/closure19 first; same AI model family as the campaign.
Shares no code with them. Statistics via numpy/scipy. usage: verdict2.py PREREG ROWS OUT.json [TRAIN_LEDGER...]"""
import json,sys,hashlib,collections; import numpy as np; from scipy import stats
C=json.load(open(sys.argv[1])); fam={}; cells=collections.defaultdict(list); n=0
for l in open(sys.argv[2]):
    r=json.loads(l)
    if isinstance(r,dict): fam[r['family']['name']]=(r['stratum'],r['family']['cls'])
    else: cells[r[0],r[1],r[2]].append(r[4]); n+=1
sh=set(C['shared_arms']); L=C['lineages_per_cell']; res={}
def get(a,r,f):
    v=cells.get((a,None if a in sh else r,f)); return np.mean(v) if v and len(v)==L else np.nan
for q in C['contrasts']:
    fs=[f for f,(s,c) in fam.items() if s in q['strata'] and q['problem_class'] in (None,c)]; R=q['replicates']
    D=np.array([[get(q['a'],r,f)-get(q['b'],r,f) for f in fs] for r in range(R)])
    if q['unit']=='G0_sd':
        sd={c:np.std([x for f in fs if fam[f][1]==c for x in cells['A',None,f]]) for c in {fam[f][1] for f in fs}}; D=D/np.array([sd[fam[f][1]] for f in fs])
    if D.size==0 or not np.isfinite(D).all(): res[q['name']]={'d':'NOT EVALUABLE','p':1.}; continue
    F=len(fs); m=D.mean(); rm=D.mean(1); fm=D.mean(0); a=F*rm.var(ddof=1); b=R*fm.var(ddof=1); e=((D-rm[:,None]-fm+m)**2).sum()/((R-1)*(F-1)); v=a+b-e
    if v>max(a,b): df=max(1,v*v/(a*a/(R-1)+b*b/(F-1)+e*e/((R-1)*(F-1))))
    else: v=max(a,b); df=R-1 if a>=b else F-1
    se=(v/(R*F))**.5; p=float(stats.t.sf(m/se,df)) if se>0 else (.5 if m==0 else float(m<0)); ci=lambda z:[float(m-stats.t.ppf(z,df)*se),float(m+stats.t.ppf(z,df)*se)]
    res[q['name']]={'est':float(m),'p':p,'ci95':ci(.975),'ci99':ci(.995),'mean_b':float(np.mean([get(q['b'],r,f) for r in range(R) for f in fs])),'unit':q['unit'],'R':R,'F':F}
for g,names in C['families_of_tests'].items():
    o=sorted(names,key=lambda k:res[k]['p']); run=0
    for i,k in enumerate(o):
        x=res[k]; run=max(run,min(1,x['p']*(len(o)-i))); x['holm']=run
        if 'est' in x: x['d']=('OK' if x['est']>=(C['sesoi_far'] if x['unit']=='G0_sd' else C['sesoi']) else 'SMALL') if run<C['alpha'] and x['ci99'][0]>0 else 'CONTRADICTED' if x['ci99'][1]<0 else 'NO'
ok=lambda *k:all(res[x].get('d')=='OK' for x in k); some=lambda k:res[k]['d'] in('OK','SMALL')
aa=res['NULL AA-A']; quiet='ci99' in aa and aa['ci99'][0]<=0<=aa['ci99'][1]; ab=['ABL '+g for g in('proposal','vocab','alloc','gate','rule','library')]
later=any(some(f'G{i}-G{i-1}') for i in range(2,9)); p3=ok('P3','C-FD') and res['P3']['est']>=C['sesoi_relative_P3']*res['P1'].get('mean_b',9e9)
base=quiet and ok('P1','P2','C-H','C-H2','C-H3'); V={'control_quiet':quiet,'P1':ok('P1'),'P2':ok('P2'),'C-H':ok('C-H'),'C-H2':ok('C-H2'),'C-H3':ok('C-H3'),'level2_from_G0':ok('TM-T0','TS-TM'),'level2_from_halfway':ok('N4-N0','N8-N4'),'editor_mid_over_G0':ok('G4-G0') if 'd' in res['G4-G0'] else None,'editor_final_over_mid':ok('LATE'),'improver_improvement':base,'causal':any(ok(x) for x in ab) and some('ABL scrambled'),'inheritance':any(ok(x) for x in ab) and later,
 'generalization':ok('T:T2_size','T:T3_budget','T:T4_reward'),'transfer':ok('T:T5_far'),'second_order':base and p3,'halfway_transplant':ok('TS-TM'),'repeated_cycle':ok('LATE','TM-T0','TS-TM','N4-N0','N8-N4') and later,'compounding':base and ok('TM-T0','TS-TM','N4-N0','N8-N4',*[f'QUARTER {i}' for i in range(1,5)])}
if not quiet: V={k:False for k in V}
json.dump({'label':'NOT BLIND','rows':n,'rows_sha256':hashlib.sha256(open(sys.argv[2],'rb').read()).hexdigest(),'contrasts':res,'verdicts':{k:bool(x) for k,x in V.items()}},open(sys.argv[3],'w'),indent=1); print(json.dumps({k:bool(x) for k,x in V.items()},indent=1))
