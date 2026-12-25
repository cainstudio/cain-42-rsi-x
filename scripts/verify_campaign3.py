import json, hashlib, os, sys
from pathlib import Path
root=Path(__file__).resolve().parent.parent
errs=[]
def load(p): return json.loads((root/p).read_text())
c3=load('experiments/campaign3/second_order_campaign3.json')
var=load('experiments/campaign3/variance_comparison.json')
null=load('experiments/campaign3/random_policy_null.json')
pre=load('experiments/campaign3/preregistration_campaign3.json')
summary=load('experiments/campaign3/campaign3_summary.json')
# 1. confirmatory diffs match
for i,(g,s) in enumerate(zip(c3['g0_yields'],c3['selected_yields'])):
    d=s-g
    if abs(d-c3['diffs'][i])>1e-9: errs.append(f'diff mismatch {i}')
# 2. mean matches
m=sum(c3['diffs'])/len(c3['diffs'])
if abs(m-c3['delta_mean'])>1e-9: errs.append(f'delta_mean mismatch {m} vs {c3["delta_mean"]}')
# 3. decision rule
rule = (c3['delta_mean']>0 and c3['ci95_lo']>0)
expected = 'SUPPORTED within synthetic scope' if rule else 'INCONCLUSIVE/NOT SUPPORTED in this run'
if c3['conclusion']!=expected: errs.append(f'conclusion mismatch {c3["conclusion"]} vs {expected}')
# 4. variance rows
for r in var['rows']:
    if abs((r['g5_old']-r['g0_old'])-r['delta_old'])>1e-9: errs.append('var old diff mismatch')
    if abs((r['g5_new']-r['g0_new'])-r['delta_new'])>1e-9: errs.append('var new diff mismatch')
# 5. null control
for nr in null['random_policy_results']:
    mnr=sum(nr['diffs'])/len(nr['diffs'])
    if abs(mnr-nr['delta_vs_g0'])>1e-9: errs.append(f'null delta mismatch {nr["policy_id"]}')
rank=sum(1 for r in null['random_policy_results'] if r['delta_vs_g0'] < c3['delta_mean'])
if rank!=null['n_random_beaten']: errs.append(f'rank mismatch {rank} vs {null["n_random_beaten"]}')
# 6. prereg has decision rule
if 'decision_rule' not in pre: errs.append('missing decision_rule in prereg')
# 7. artifact existence
arts=['experiments/campaign3/preregistration_campaign3.json','experiments/campaign3/variance_comparison.json','experiments/campaign3/second_order_campaign3.json','experiments/campaign3/random_policy_null.json','reports/CAMPAIGN3_REPORT.md']
for a in arts:
    if not (root/a).exists(): errs.append(f'missing {a}')
# 8. hashes
hashes={}
for a in arts:
    hashes[a]=hashlib.sha256((root/a).read_bytes()).hexdigest()
# 9. summary consistency
if summary['confirmatory']['conclusion']!=c3['conclusion']: errs.append('summary conclusion mismatch')
if summary['variance_comparison']['conclusion']!=var['conclusion']: errs.append('summary variance mismatch')
out={'ok':len(errs)==0,'errors':errs,'n_confirmatory_episodes':len(c3['diffs']),'n_variance_episodes':len(var['rows']),'n_random_policies':len(null['random_policy_results']),'artifact_sha256':hashes}
print(json.dumps(out, indent=2))
sys.exit(0 if not errs else 1)
