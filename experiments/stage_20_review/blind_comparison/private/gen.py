import json,random
S='/root/stage20-recheck/'; C=json.load(open(S+'shared_rows/prereg.json')); arms={}
for q in C['contrasts']:
    for a in (q['a'],q['b']): arms[a]=max(arms.get(a,0),q['replicates'])
order=['A','S1','S2','S3','S4','S5','S6','S7','C']
def make(name,seed,mod=None,drop=None,sr=.0012,sf=.0015,sc=.004):
    r=random.Random(seed); e={a:0. for a in arms}
    for i,a in enumerate(order): e[a]=.009*i
    for a in arms:
        if a.startswith(('C-','M-')) or a in('E','FD','FT','B','H','H2','H3'): e[a]=e['C']-.02
    e.update(TM=.012,TS=.024,N4=.012,N8=.024,CB=.08,Cx4=.09,Ex4=.06,D2=.004,D4=.008,D8=.012,PLACEBO=0,RANDOM=-.01,E4=.03) if False else e.update({k:v for k,v in dict(TM=.012,TS=.024,N4=.012,N8=.024,CB=.08,Cx4=.09,Ex4=.06,D2=.004,D4=.008,D8=.012,RANDOM=-.01).items() if k in arms})
    if mod: mod(e)
    re={(a,k):r.gauss(0,sr) for a,R in arms.items() for k in range(R)}
    with open(S+f'shared_rows/{name}.jsonl','w') as f:
        for s in C['strata']:
            for i in range(C['families_per_stratum']):
                n=f'{s}_{i:02d}'; f.write(json.dumps({'family':{'name':n,'cls':1+i%2 if s=='T5_far' else 0},'stratum':s})+'\n'); b=r.gauss(.09,.008)
                for a,R in arms.items():
                    fe=0 if a=='A' else r.gauss(0,sf)
                    for k in ([None] if a in C['shared_arms'] else range(R)):
                        if drop==(a,k,n): continue
                        for j in range(C['lineages_per_cell']): f.write(json.dumps([a,k,n,j,round(b+e[a]+fe+(re[a,k] if k is not None else 0)+r.gauss(0,sc),10),3296,5000,1,2,['m','m'],str(j)])+'\n')
cases={'pass':dict(),'loudAA':dict(mod=lambda e:e.update(AA=.004)),'missing':dict(drop=('E',3,'T2_size_05')),'belowmin':dict(mod=lambda e:e.update(E=e['C']-.002),sr=.0004,sf=.0006,sc=.002),'plateauQ4':dict(mod=lambda e:e.update(S6=e['C'],S7=e['C']))}
k=list(cases); random.Random('order20').shuffle(k); m={}
for i,c in enumerate(k,1): make(f'case{i}',1000+i,**cases[c]); m[f'case{i}']=c
json.dump(m,open(S+'private/key.json','w'))
