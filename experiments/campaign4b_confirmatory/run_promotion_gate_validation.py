#!/usr/bin/env python3
"""Synthetic promotion-gate validation (development diagnostic).
Constructs labeled cases where ground truth is known by construction.
This validates gate behavior on synthetic cases, NOT real-world false-promotion rate.
"""

# CAMPAIGN 4F.10: fail-closed boundary (no unprotected execution)
import argparse as _ap, importlib.util as _iu
from pathlib import Path as _Path
_pre=_ap.ArgumentParser(add_help=False)
_pre.add_argument('--execution-mode', default='development')
_pre.add_argument('--experiment-id', default='promotion_gate_validation')
_pre.add_argument('--auth-record', default='')
_pre.add_argument('--prereg', default='')
_pre.add_argument('--config-hash-file', default='')
_pre.add_argument('--requested-budget', type=float, default=0.0)
_known,_rest=_pre.parse_known_args()
_root=_Path(__file__).resolve()
_found=False
for _up in [_root.parent,_root.parent.parent,_root.parent.parent.parent,_root.parent.parent.parent.parent]:
    _cand=_up/'experiments/campaign4f3/execution_boundary.py'
    if _cand.exists():
        _spec=_iu.spec_from_file_location('_eb',str(_cand)); _eb=_iu.module_from_spec(_spec); _spec.loader.exec_module(_eb)
        _eb.guard(mode=_known.execution_mode, experiment_id=_known.experiment_id, prereg_path=_known.prereg, config_path=_known.config_hash_file, requested_budget=_known.requested_budget, auth_record_path=_known.auth_record, runner_id='run_promotion_gate_validation.py')
        _found=True; break
if not _found:
    raise SystemExit('{"ok":false,"error":"execution_boundary_not_found_fail_closed"}')

import json, random, math, statistics
from pathlib import Path

def mean(xs): return sum(xs)/len(xs) if xs else 0.0
def stdev(xs): return statistics.pstdev(xs) if len(xs)>1 else 0.0

def lcb(ys,z=1.0):
    m=mean(ys); s=stdev(ys) if len(ys)>1 else 0.0; se=s/math.sqrt(len(ys)) if ys else 0.0
    return m-z*se

def gate(screen_ys, confirm_ys, min_improvement=0.0, z=1.0, max_degradation=0.05):
    # mirrors FailureConditioned/ReliabilityFirst logic (simplified)
    screen_m=mean(screen_ys); conf_m=mean(confirm_ys)
    all_ys=screen_ys+confirm_ys
    m_all=mean(all_ys); s_all=stdev(all_ys) if len(all_ys)>1 else 0.0; se_all=s_all/math.sqrt(len(all_ys))
    final_lcb=m_all - z*se_all
    degradation=max(0.0, screen_m-conf_m)
    reasons=[]
    if final_lcb <= min_improvement: reasons.append('lcb_below_min')
    if degradation > max_degradation: reasons.append('confirm_degradation_exceeds_max')
    if len(all_ys) < 4: reasons.append('insufficient_evidence')
    decision='PROMOTE' if not reasons else 'REJECT'
    return decision,reasons,{'final_lcb':final_lcb,'degradation':degradation,'screen_mean':screen_m,'confirm_mean':conf_m}

rng=random.Random(42)
cases=[]
# 1. genuinely improving (stable positive)
for i in range(30):
    screen=[rng.gauss(0.08,0.02) for _ in range(2)]
    confirm=[rng.gauss(0.07,0.02) for _ in range(2)]
    cases.append(('true_improver',screen,confirm))
# 2. non-improving (around zero)
for i in range(30):
    screen=[rng.gauss(0.0,0.03) for _ in range(2)]
    confirm=[rng.gauss(0.0,0.03) for _ in range(2)]
    cases.append(('non_improver',screen,confirm))
# 3. screening-only gain (regresses on confirm) - winner's curse
for i in range(30):
    screen=[rng.gauss(0.10,0.02) for _ in range(2)]
    confirm=[rng.gauss(-0.01,0.02) for _ in range(2)]
    cases.append(('screen_only_regresses',screen,confirm))
# 4. seed-specific/lucky (high variance)
for i in range(30):
    screen=[rng.gauss(0.12,0.15) for _ in range(2)]
    confirm=[rng.gauss(-0.02,0.15) for _ in range(2)]
    cases.append(('lucky_high_variance',screen,confirm))
# 5. insufficient evidence
for i in range(10):
    screen=[rng.gauss(0.05,0.02) for _ in range(1)]
    confirm=[rng.gauss(0.05,0.02) for _ in range(1)]
    cases.append(('insufficient_evidence',screen,confirm))

results=[]
for label,screen,confirm in cases:
    dec,reasons,info=gate(screen,confirm)
    results.append({'label':label,'decision':dec,'reasons':reasons,**info})

# summarize
from collections import defaultdict, Counter
by=defaultdict(list)
for r in results: by[r['label']].append(r)
summary={}
for label,rs in by.items():
    promoted=sum(1 for r in rs if r['decision']=='PROMOTE')
    summary[label]={'n':len(rs),'promoted':promoted,'rejected':len(rs)-promoted,'promotion_rate':promoted/len(rs)}

# key rates
fp = summary['non_improver']['promotion_rate'] + summary['screen_only_regresses']['promotion_rate'] + summary['lucky_high_variance']['promotion_rate']
fp_denom = 3
report={
 'schema':'rsix.campaign4b_confirmatory.gate_validation.v1',
 'status':'SYNTHETIC_DIAGNOSTIC_ONLY',
 'note':'Ground truth is by construction on synthetic cases. NOT a real false-promotion rate on actual policy candidates.',
 'gate':{'z':1.0,'max_degradation':0.05,'min_improvement':0.0,'min_evidence_n':4},
 'summary':summary,
 'interpretation':{
   'true_improver_promotion_rate':summary['true_improver']['promotion_rate'],
   'non_improver_promotion_rate':summary['non_improver']['promotion_rate'],
   'screen_only_regresses_promotion_rate':summary['screen_only_regresses']['promotion_rate'],
   'lucky_high_variance_promotion_rate':summary['lucky_high_variance']['promotion_rate'],
   'insufficient_evidence_promotion_rate':summary['insufficient_evidence']['promotion_rate'],
 },
 'limitations':['Synthetic only; real candidate distributions differ','Does not validate frozen 4B PDE gate implementation directly','No adversarial optimization against gate','Small synthetic sample']
}
out=Path('experiments/campaign4b_confirmatory/PROMOTION_GATE_VALIDATION_RESULTS.json')
out.write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report,indent=2))
