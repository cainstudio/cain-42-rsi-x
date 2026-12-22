import json; S='/root/stage20-recheck/'; E=json.load(open(S+'private/expected.json')); key=json.load(open(S+'private/key.json')); rep=[]
for i in range(1,6):
    c=f'case{i}'; b=json.load(open(f'/root/stage20-blind/out/v2_reviewer/{c}.json')); r=json.load(open(S+f'private/{c}_res.json')); v2=json.load(open(S+f'private/{c}_v2.json')); e=E[c]; B=b['contrasts']; dn=[]; num={}
    for n,x in r['contrasts'].items():
        y=B.get(n)
        if y is None: dn.append((n,'missing in blind')); continue
        if 'diff' not in x or not y.get('evaluable'):
            if ('diff' in x)!=bool(y.get('evaluable')): dn.append((n,'evaluable differs'))
            continue
        k=max(abs(x['diff']-y['diff']),*(abs(p-q) for p,q in zip(x['ci99']+x['ci95'],y['ci99']+y['ci95'])),abs(x['p_null']-y['p'])); num[n]=k
        if n in e['decisions'] and x['verdict']!=y['decision']: dn.append((n,x['verdict'],y['decision']))
    P={'First-order improvement':'first_order_improvement','Improver improvement':'improver_improvement_equal_deployment_compute','Held-out performance':'held_out_performance','Invention':'invention','Causal attribution':'causal_attribution','Generalization':'generalization','Transfer':'transfer','Functional inheritance':'functional_inheritance','Second-order improvement':'second_order_improvement','Repeated cycle':'repeated_cycle','Sustained compounding':'sustained_compounding'}
    pos=lambda x: x is True or str(x).startswith('SUPPORTED'); vd=[(k,b['verdicts'][k],e['verdicts'][q]) for k,q in P.items() if pos(b['verdicts'][k])!=pos(e['verdicts'][q])]
    big=sorted(num.items(),key=lambda z:-z[1])[:3]
    print(f"{c} [{key[c]}] code: {e['overall']} | blind: {b['label']}\n   numeric max {big}\n   decisions {dn}\n   verdicts {vd}"); rep.append({'case':c,'construction':key[c],'campaign_label':e['overall'],'blind_label':b['label'],'largest_numeric_differences':big,'decision_differences':dn,'verdict_differences':vd})
json.dump(rep,open(S+'three_way_v2.json','w'),indent=1)
