#!/usr/bin/env python3
import json, statistics
from pathlib import Path
root=Path(__file__).resolve().parents[2]
c3 = json.loads((root/'experiments/campaign3/second_order_campaign3.json').read_text())
null = json.loads((root/'experiments/campaign3/random_policy_null.json').read_text())
var = json.loads((root/'experiments/campaign3/variance_comparison.json').read_text())

sel = c3['selection_scores']  # G0,G5-G10 means over 5 selection episodes
conf = {'G0': c3['g0_mean_yield'], c3['selected_policy']: c3['selected_mean_yield']}
# winner's curse indicators
selected = c3['selected_policy']
selection_gap = sel[selected] - sel['G0']
confirm_gap = c3['delta_mean']
shrinkage = selection_gap - confirm_gap

# random null
rand_deltas = [r['delta_vs_g0'] for r in null['random_policy_results']]
out = {
    'schema':'rsix.campaign4b.diagnostic.v1',
    'source_campaign3': {
        'selection_scores_5ep_mean': sel,
        'selected_policy': selected,
        'selected_selection_score': sel[selected],
        'selected_confirmatory_mean_yield': c3['selected_mean_yield'],
        'g0_confirmatory_mean_yield': c3['g0_mean_yield'],
        'selection_gap_selected_minus_g0': selection_gap,
        'confirmatory_gap_selected_minus_g0': confirm_gap,
        'winner_curse_shrinkage': shrinkage,
        'confirmatory_ci95': [c3['ci95_lo'], c3['ci95_hi']],
        'confirmatory_p_one_sided': c3['p_one_sided'],
    },
    'random_null': {
        'n_random': len(rand_deltas),
        'random_deltas_vs_g0': rand_deltas,
        'random_mean_delta': statistics.mean(rand_deltas),
        'random_sd_delta': statistics.pstdev(rand_deltas),
        'best_random_delta': max(rand_deltas),
        'selected_delta': c3['delta_mean'],
        'selected_beats_all_random': c3['delta_mean'] > max(rand_deltas),
        'selected_rank_among_random_plus_selected': 1 + sum(1 for d in rand_deltas if d > c3['delta_mean']),
    },
    'measurement': {
        'sd_ratio_all_seeds_over_1seed': var['sd_ratio_new_over_old'],
        'ci_width_ratio': var['ci_width_ratio_new_over_old'],
        'conclusion': var['conclusion'],
    },
    'diagnosis': [
        'Selection used 5 episodes (noisy) then confirmatory used 20; selected policy regressed toward G0 (winner\'s curse shrinkage observed).',
        'Selected policy (G9) is inside random-policy range (best random delta > selected delta).',
        'Procedure-level superiority over random search NOT established.',
        'Measurement correction (all_seeds) reduces noise modestly but does not solve selection reliability.',
    ],
}
Path(root/'experiments/campaign4b/CAMPAIGN4B_FAILURE_TAXONOMY.md').write_text(
    '# Campaign 4B Failure Taxonomy (from Campaign 3/4 evidence)\n\n'
    '## Observed failure modes\n'
    '1. **Winner\'s curse / selection optimism**: selection gap (G9-G0 on 5-ep screen)=%.4f; confirmatory gap=%.4f; shrinkage=%.4f.\n' % (selection_gap, confirm_gap, shrinkage)
    + '2. **Random-range selection**: best random delta %.4f > selected delta %.4f (selected beats %d/%d random).\n' % (max(rand_deltas), c3['delta_mean'], sum(1 for d in rand_deltas if c3['delta_mean']>d), len(rand_deltas))
    + '3. **Underpowered confirmatory**: n=20 paired episodes, observed SD=%.4f, power for delta=0.02 is ~37%% (see power report).\n' % (statistics.pstdev(c3['diffs']))
    + '4. **Procedure-level non-superiority**: Campaign 4 dev pilot (PDE vs RPS, matched budget) delta +0.00278 CI [-0.01256,0.02299], win rate 2/5 -> REDESIGN.\n'
    + '5. **Screening-to-holdout prediction gap**: not fully instrumented in C3/C4 artifacts (candidate-level screening vs fresh-holdout traces missing). BLOCKED for precise rank-correlation until instrumented.\n'
    + '\n## Required fix\n- Uncertainty-aware selection (LCB), minimum evidence threshold, sequential/racing allocation, holdout-calibrated promotion, and procedure-level matched-budget comparison with sufficient power.\n'
)
Path(root/'experiments/campaign4b/CAMPAIGN4B_DIAGNOSTIC.json').write_text(json.dumps(out, indent=2)+'\n')
print(json.dumps(out, indent=2))
