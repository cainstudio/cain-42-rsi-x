#!/usr/bin/env python3
import json, math, statistics
from pathlib import Path
def n_for_power(delta, sd, alpha=0.05, power=0.8):
    z_a=1.6448536269514722; z_b=0.8416212335729143
    return math.ceil(((z_a+z_b)*sd/delta)**2)
def main():
    root=Path(__file__).resolve().parents[2]
    # try local c3
    c3p = root/'experiments/campaign3/second_order_campaign3.json'
    if c3p.exists():
        diffs=json.loads(c3p.read_text())['diffs']
        sd=statistics.pstdev(diffs); mean=statistics.mean(diffs); n_obs=len(diffs)
    else:
        sd=0.06782811659345003; mean=0.021264498115106414; n_obs=20
    plan={
        'schema':'rsix.campaign4f1.resource_plan.v1',
        'source':'C3 paired diffs' if c3p.exists() else 'C3 reported constants',
        'observed_sd':sd,'observed_mean':mean,'observed_n':n_obs,
        'mde':0.02,'alpha_one_sided':0.05,'power':0.8,
        'required_paired_episodes':n_for_power(0.02,sd,0.05,0.8),
        'sensitivity':[{ 'mde':d,'n_required':n_for_power(d,sd,0.05,0.8)} for d in [0.01,0.02,0.03,0.05]],
        'classification':'CONFIRMATORY_AUTHORIZATION_REQUIRED',
        'note':'Planner does not launch experiments. Confirmatory blocked without external authorization + frozen prereg.'
    }
    out=Path(__file__).resolve().parent/'RESOURCE_PLAN.json'
    out.write_text(json.dumps(plan,indent=2)+'\n')
    print(json.dumps(plan,indent=2))
if __name__=='__main__': main()
