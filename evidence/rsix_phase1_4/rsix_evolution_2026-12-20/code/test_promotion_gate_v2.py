#!/usr/bin/env python3
import copy, json, os, subprocess, sys
sys.path.insert(0, os.path.dirname(__file__))
import promotion_gate_v2 as G

fails = 0
def check(name, cond):
    global fails
    print(('PASS ' if cond else 'FAIL ') + name)
    if not cond: fails += 1

POL = {
  "candidate":"X","generation":0,"alpha":0.05,
  "criteria":[
    {"id":"beats_matched","kind":"superiority","contrast":"H1","delta":0.05},
    {"id":"beats_cache","kind":"superiority","contrast":"H3_cache","delta":0.05},
    {"id":"unseen_transfer_ni","kind":"noninferiority","contrast":"H6_unseen","delta":0.05,"tag":"unseen"},
    {"id":"struct_ni","kind":"noninferiority","contrast":"H7_struct","delta":0.05,"tag":"struct"},
    {"id":"cost","kind":"cost_ratio","compute_key":"compute","candidate":"X","reference":"MATCHED","max_ratio":1.10},
    {"id":"resources","kind":"resource_budget","latency_ms":1000,"memory_mb":256,"tokens":0},
    {"id":"verification","kind":"verification"},
    {"id":"repro","kind":"reproducibility","min_rerun":4},
    {"id":"seeds","kind":"seed_coverage","min_seeds":8}
  ]
}
GOOD = {
  "n_worlds": 32,
  "contrasts": {
    "H1": {"mean":0.12,"p_boot":0.001,"one_sided_lcb95":0.08,"ci95":[0.06,0.18]},
    "H3_cache": {"mean":0.08,"p_boot":0.01,"one_sided_lcb95":0.03,"ci95":[0.01,0.15]},
    "H6_unseen": {"mean":-0.01,"p_boot":0.6,"one_sided_lcb95":-0.03,"ci95":[-0.06,0.04]},
    "H7_struct": {"mean":-0.01,"p_boot":0.6,"one_sided_lcb95":-0.02,"ci95":[-0.05,0.03]}
  },
  "compute": {"X": 100.0, "MATCHED": 100.0}
}
VT = "  V6 re-executed world 1: identical\n  V6 re-executed world 2: identical\n  V6 re-executed world 3: identical\n  V6 re-executed world 4: identical\nVERIFY: PASS\nTAMPER: ALL DETECTED\n"
RES = {"latency_ms": 100, "memory_mb": 64, "tokens": 0}

check('all pass -> PROMOTE', G.decide(POL, GOOD, VT, RES)['decision']=='PROMOTE')

bad = copy.deepcopy(GOOD); bad['contrasts']['H6_unseen']['one_sided_lcb95'] = -0.2
check('negative transfer -> REJECT', G.decide(POL,bad,VT,RES)['decision']=='REJECT')

bad = copy.deepcopy(GOOD); bad['contrasts']['H1']['mean'] = -0.01
check('no matched-compute gain -> REJECT', G.decide(POL,bad,VT,RES)['decision']=='REJECT')

bad = copy.deepcopy(GOOD); del bad['contrasts']['H6_unseen']
check('missing OOD contrast -> REJECT', G.decide(POL,bad,VT,RES)['decision']=='REJECT')

bad = copy.deepcopy(GOOD); bad['contrasts']['H1']['p_boot'] = 0.2
check('insignificant -> REJECT', G.decide(POL,bad,VT,RES)['decision']=='REJECT')

bad = copy.deepcopy(GOOD); bad['compute']['X'] = 200
check('cost over budget -> REJECT', G.decide(POL,bad,VT,RES)['decision']=='REJECT')

check('no verifier -> REJECT', G.decide(POL,GOOD,None,RES)['decision']=='REJECT')

check('tamper/different rerun -> REJECT', G.decide(POL,GOOD,VT+"  V6 re-executed world 5: DIFFERENT\n",RES)['decision']=='REJECT')

bad = copy.deepcopy(GOOD); bad['n_worlds'] = 2
check('insufficient seeds -> REJECT', G.decide(POL,bad,VT,RES)['decision']=='REJECT')

badres = {"latency_ms": 5000, "memory_mb": 64, "tokens": 0}
check('latency budget exceeded -> REJECT', G.decide(POL,GOOD,VT,badres)['decision']=='REJECT')

# policy lint: no aggregate-score-only promotion
pol = copy.deepcopy(POL)
pol['criteria'] = [c for c in pol['criteria'] if c['kind']!='noninferiority']
check('policy missing OOD NI -> REJECT by lint', G.decide(pol,GOOD,VT,RES)['decision']=='REJECT')

pol = copy.deepcopy(POL)
pol['criteria'] = [c for c in pol['criteria'] if c['kind']!='superiority']
check('policy missing superiority -> REJECT by lint', G.decide(pol,GOOD,VT,RES)['decision']=='REJECT')

pol = copy.deepcopy(POL)
pol['criteria'] = [c for c in pol['criteria'] if not (c['kind']=='superiority' and 'cache' in c['id'])]
check('policy missing memorization guard -> REJECT by lint', G.decide(pol,GOOD,VT,RES)['decision']=='REJECT')

pol = copy.deepcopy(POL)
pol['criteria'].append({'id':'bad','kind':'vibes'})
check('unknown criterion kind -> REJECT', G.decide(pol,GOOD,VT,RES)['decision']=='REJECT')

# regression_max criterion
pol = copy.deepcopy(POL)
pol['criteria'].append({'id':'reg','kind':'regression_max','contrast':'H6_unseen','max_regression':0.05})
good2 = copy.deepcopy(GOOD); good2['regressions']={'H6_unseen':{'max_regression':0.01,'per_world':[]}}
check('regression within bound passes', G.decide(pol,good2,VT,RES)['decision']=='PROMOTE')
bad2 = copy.deepcopy(good2); bad2['regressions']['H6_unseen']['max_regression']=0.2
check('regression over bound rejects', G.decide(pol,bad2,VT,RES)['decision']=='REJECT')

# novelty ratio
pol = copy.deepcopy(POL)
pol['criteria'].append({'id':'novelty','kind':'novelty','field':'novelty_ratio','min_ratio':0.2})
good3 = copy.deepcopy(GOOD); good3['novelty']={'novelty_ratio':0.22}
check('novelty ratio passes', G.decide(pol,good3,VT,RES)['decision']=='PROMOTE')
bad3 = copy.deepcopy(GOOD); bad3['novelty']={'novelty_ratio':0.01}
check('novelty ratio fails (memorization risk)', G.decide(pol,bad3,VT,RES)['decision']=='REJECT')

# NaN fails closed
bad = copy.deepcopy(GOOD); bad['contrasts']['H1']['mean'] = float('nan')
check('NaN fails closed', G.decide(POL,bad,VT,RES)['decision']=='REJECT')

print(f"\n{'ALL PASS' if fails==0 else str(fails)+' FAIL'}")
sys.exit(1 if fails else 0)
