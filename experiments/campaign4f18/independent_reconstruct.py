#!/usr/bin/env python3
import json, math, random, statistics
from pathlib import Path
d=json.loads(Path('experiments/campaign4f18/dev_pilot_results.json').read_text())
trials=d['trials']
def mean(xs): return sum(xs)/len(xs)
def stdev(xs): return statistics.pstdev(xs) if len(xs)>1 else 0.0
def paired_bootstrap_ci(diffs,n=4000,alpha=0.05,seed=0):
    r=random.Random(seed); m=mean(diffs); sams=[]
    for _ in range(n): sams.append(mean([r.choice(diffs) for _ in diffs]))
    sams.sort(); lo=sams[int(alpha/2*n)]; hi=sams[int((1-alpha/2)*n)-1]
    p=sum(1 for v in sams if v<=0)/len(sams); return (m,lo,hi,p)

r_conf=[t['random']['confirm_mean'] for t in trials]
g_conf=[t['guided']['confirm_mean'] for t in trials]
r_hold=[t['random']['hold_mean'] for t in trials]
g_hold=[t['guided']['hold_mean'] for t in trials]
conf_d=[t['delta_confirm_guided_minus_random'] for t in trials]
hold_d=[t['delta_hold_guided_minus_random'] for t in trials]

m,lo,hi,p = paired_bootstrap_ci(conf_d,4000,0.05,0)
mh,loh,hih,ph = paired_bootstrap_ci(hold_d,4000,0.05,0)
out={
  'n_trials':len(trials),
  'random_confirm_mean':mean(r_conf),
  'guided_confirm_mean':mean(g_conf),
  'random_hold_mean':mean(r_hold),
  'guided_hold_mean':mean(g_hold),
  'confirm_delta_guided_minus_random':{'mean':m,'sd':stdev(conf_d),'ci95_lo':lo,'ci95_hi':hi,'p_one_sided':p,'win_rate':sum(1 for x in conf_d if x>0)/len(conf_d)},
  'holdout_delta_guided_minus_random':{'mean':mh,'sd':stdev(hold_d),'ci95_lo':loh,'ci95_hi':hih,'p_one_sided':ph,'win_rate':sum(1 for x in hold_d if x>0)/len(hold_d)},
  'reported_random_confirm_mean': d['random_confirm_mean'],
  'reported_guided_confirm_mean': d['guided_confirm_mean'],
}
out['match_random_confirm_mean']=abs(out['random_confirm_mean']-d['random_confirm_mean'])<1e-12
out['match_guided_confirm_mean']=abs(out['guided_confirm_mean']-d['guided_confirm_mean'])<1e-12
out['match_confirm_delta_mean']=abs(out['confirm_delta_guided_minus_random']['mean']-d['confirm_delta_guided_minus_random']['mean'])<1e-12
out['match_holdout_delta_mean']=abs(out['holdout_delta_guided_minus_random']['mean']-d['holdout_delta_guided_minus_random']['mean'])<1e-12
out['verdict']='MATCH' if all(out[k] for k in ['match_random_confirm_mean','match_guided_confirm_mean','match_confirm_delta_mean','match_holdout_delta_mean']) else 'MISMATCH'
print(json.dumps(out,indent=2))
Path('experiments/campaign4f18/independent_reconstruction.json').write_text(json.dumps(out,indent=2))
