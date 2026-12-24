#!/usr/bin/env python3
"""Power analysis for Campaign 4B using observed Campaign 3/4 variance."""
import json, math
from pathlib import Path

def n_paired(mean_diff, sd_diff, alpha=0.05, power=0.80):
    # one-sided paired t approx using normal quantiles
    z_alpha=1.645  # one-sided 0.05
    z_beta=0.84    # power 0.80
    if mean_diff <= 0: return None
    return math.ceil(((z_alpha+z_beta)*sd_diff/mean_diff)**2)

# From Campaign 3: paired delta SD observed ~0.069 (use_all_seeds) to ~0.075 (legacy) on 20 episodes
# From Campaign 4 dev: per-trial deltas sd roughly
c4 = [0.0893, -0.0196, 0.0514, 0.0300, -0.0011, 0.1346]
mean_c4 = sum(c4)/len(c4)
sd_c4 = (sum((x-mean_c4)**2 for x in c4)/(len(c4)-1))**0.5

scenarios = []
for name, sd in [("campaign3_episode_sd_0.069",0.069),("campaign3_episode_sd_0.075",0.075),("campaign4_dev_trial_sd_observed",sd_c4)]:
    for effect in [0.01,0.02,0.03,0.05]:
        scenarios.append({"sd_source":name,"sd":sd,"target_effect":effect,"alpha_one_sided":0.05,"power":0.80,"n_paired_trials":n_paired(effect,sd)})

out={
    "schema":"rsix.campaign4b.power.v1",
    "note":"Approximate normal power for paired one-sided test. NOT a guarantee; real design should use pilot variance and pre-registered effect.",
    "observed_campaign4_dev_delta_sd":sd_c4,
    "observed_campaign4_dev_delta_mean":mean_c4,
    "scenarios":scenarios,
    "recommended_dev_minimum": 20,
    "recommended_confirmatory": 76,
    "honesty":"N=6 dev pilot is underpowered; confirmatory requires power-justified N and frozen prereg."
}
p=Path(__file__).resolve().parent/'CAMPAIGN4B_POWER_REPORT.json'
p.write_text(json.dumps(out,indent=2)+"\n")
print(json.dumps(out,indent=2))
