"""Budget use and generations per arm, on throw-away families. Reads the campaign engine (this check is about the engine itself)."""
import os,sys,json,collections,statistics as st
os.environ['STAGE19_BUILD']='/root/stage20-recheck/build'; os.environ['STAGE19_THREADS']='1'; sys.dont_write_bytecode=True
S='/root/stage20/repo/experiments/stage_20'; sys.path[:0]=[S,S+'/src']
import run19,eval19 as E,lib19 as X; from meta19 import LB,Ledger; from families19 import final_families
import tempfile; from pathlib import Path
meta=run19.load_meta([sys.argv[1]]); [meta.setdefault(('NONMETA',k[1]),{'solver':['m','m']}) for k in list(meta)]; fams=[f for s in ('T1_near','T2_size','T3_budget') for f in final_families('RECHECK-THROWAWAY',s,3)]
rows=E.evaluate(meta,fams,4,Ledger(Path(tempfile.mkdtemp())/'l',1e15,{}),'RECHECK-THROWAWAY')
cost={n:X.gen_cost(g) for n,r,g,b,sp in E.arms(meta)}; mult={n:b for n,r,g,b,sp in E.arms(meta)}; d=collections.defaultdict(list); [d[r[0]].append(r) for r in rows]
print('LB',LB); print('%-16s %8s %8s %6s %6s %6s'%('arm','gen_cost','runs','use%','gens','g<1'))
for a,v in d.items(): print('%-16s %8.0f %8.0f %6.1f %6.2f %6d'%(a,cost[a],st.mean(r[5] for r in v),100*st.mean(r[5] for r in v)/LB/mult[a],st.mean(r[8] for r in v),sum(r[8]<1 for r in v)))
print('training arms: ',[(k[0],m.get('metagens'),m.get('used'),m.get('adopted')) for k,m in meta.items()])
