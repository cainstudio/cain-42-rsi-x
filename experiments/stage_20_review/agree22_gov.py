"""Random synthetic campaigns -> campaign analysis+closure versus verdict2. usage: agree.py N"""
import sys,json,random,subprocess,tempfile,os; from pathlib import Path
S=Path('/root/stage20-recheck/gov/experiments/stage_20'); H=Path(__file__).parent; sys.dont_write_bytecode=True; sys.path[:0]=[str(S)]
C=json.load(open(S/'prereg.json')); import analysis19 as A, closure19 as Z; A.BOOT=20
arms={}
for q in C['contrasts']:
    for a in (q['a'],q['b']): arms[a]=max(arms.get(a,0),q['replicates'])
K=dict.fromkeys(['first_order_g0_gain_ci99_above_0','engine_generated_motif_in_final_genomes','recalculation','reproduction','integrity','limitation_recorded_before_experiment','protocol_followed','publication'],True); Q={'verdict':'QUALIFIED'}
r=random.Random(77); dis=0; seen={}; d=Path(tempfile.mkdtemp(dir=H)); PY='/root/cain-e179x/venv/bin/python'
order=['A','S1','S2','S3','S4','S5','S6','S7','C']
for t in range(int(sys.argv[1])):
    lvl=r.choice([0,.003,.006,.009]); eff={a:r.choice([0,0,lvl,-lvl/2]) for a in arms}
    for i,a in enumerate(order): eff[a]=lvl*i+r.gauss(0,.001)
    for a in arms:
        if a.startswith('C-') or a.startswith('M-') or a in('E','FD','FT','B','H','H2','H3') : eff[a]=eff['C']-r.choice([0,.006,.012,.02])
    eff['A']=eff['AA']=0; eff['T0']=0; eff['TM']=r.choice([0,.012]); eff['TS']=eff['TM']+r.choice([0,.012]); eff['N0']=0; eff['N4']=r.choice([0,.012,.012]); eff['N8']=eff['N4']+r.choice([0,.012,.012]); good=r.random()<.35; drop=(not good) and r.random()<.15; [eff.update({x:eff['C']-.02 for x in arms if x.startswith(('C-','M-')) or x in('E','FD','FT','B','H','H2','H3')}),eff.update({x:.009*i for i,x in enumerate(order)}),eff.update(TM=.012,TS=.024,N4=.012,N8=.024)] if good else None; good and eff.update({x:eff['C']-.02 for x in arms if x.startswith(('C-','M-')) or x in('E','FD','FT','B','H','H2','H3')}); tgt=r.choice(sorted(set(arms)-set(C['shared_arms'])))
    sr,sf,sc=r.choice([(.001,.002,.004),(.003,.003,.006)]); p=d/'rows.jsonl'
    with open(p,'w') as f:
        for s in C['strata']:
            for i in range(C['families_per_stratum']):
                n=f'{s}_{i}'; cls=(1+i%2) if s=='T5_far' else 0; f.write(json.dumps({'family':{'name':n,'cls':cls},'stratum':s})+'\n'); b=r.gauss(.09,.01)
                for a,R in arms.items():
                    fe=r.gauss(0,sf) if a not in('A',) else 0
                    for rep in ([None] if a in C['shared_arms'] else range(R)):
                        if drop and a==tgt and rep==0 and i==3: continue
                        re=random.Random(f'{t}{a}{rep}').gauss(0,sr) if rep is not None else 0
                        for j in range(C['lineages_per_cell']): f.write(json.dumps([a,rep,n,j,round(b+eff[a]+fe+re+r.gauss(0,sc),10),3296,1000,1,2,["m","m"],"1"])+'\n')
    if t!=22: continue
    try: res,dec,comp,_=A.main(str(p),str(d/'res.json')); z=Z.verdicts({'contrasts':res,'decisions':dec,'compute':comp},Q,K); v=z['verdicts']
    except Exception as e: print(t,'CAMPAIGN CODE CRASH',type(e).__name__,e,'dropped' if drop else ''); dis+=1; continue
    subprocess.run([PY,str(H/'verdict2.py'),str(S/'prereg.json'),str(p),str(d/'v2.json')],check=True,stdout=subprocess.DEVNULL); W=json.load(open(d/'v2.json')); w=W['verdicts']; X=W['contrasts']
    m={'SUPPORTED':'OK','SUPPORTED, BELOW SMALLEST EFFECT OF INTEREST':'SMALL','NOT SUPPORTED':'NO'}
    for n,x in dec.items():
        if m.get(x,x)!=X[n]['d']: print(t,'DECISION',n,x,X[n]); dis+=1
    for n,x in res.items():
        if 'diff' in x and (abs(x['diff']-X[n]['est'])>1e-9 or abs(x['p_null']-X[n]['p'])>1e-6 or max(abs(a-b) for a,b in zip(x['ci99'],X[n]['ci99']))>1e-6): print(t,'NUMBER',n,x['p_null'],X[n]['p']); dis+=1
    pairs={'improver_improvement':'improver_improvement_equal_deployment_compute','causal':'causal_attribution','inheritance':'functional_inheritance','generalization':'generalization','transfer':'transfer','second_order':'second_order_improvement','repeated_cycle':'repeated_cycle','compounding':'sustained_compounding'}
    for a,b in pairs.items():
        if w[a]!=str(v[b]).startswith('SUPPORTED'): print(t,'VERDICT',a,w[a],v[b]); dis+=1
        k=(a,w[a]); seen[k]=seen.get(k,0)+1
print('A/A 99% interval',res['NULL AA-A']['ci99']); print('campaigns',sys.argv[1],'disagreements',dis); print('coverage (both outcomes seen?)',{str(k):n for k,n in sorted(seen.items())}); print('kept in',d)
