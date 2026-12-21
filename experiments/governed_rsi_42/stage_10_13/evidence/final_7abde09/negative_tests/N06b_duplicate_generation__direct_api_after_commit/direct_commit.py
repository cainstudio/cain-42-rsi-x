import sys
sys.path.insert(0, '/root/stage10_13/repo/experiments/governed_rsi_42/stage_10_13/src')
import gen_governor as g
gov = None
try:
    gov = g.Governor('/root/stage10_13/runs/final_7abde09/negative_tests/N06b_duplicate_generation__direct_api_after_commit/out')
    gov.commit('G1', 'commit_generation', 1, 'generations/G1', {'lineage.json': 'forged'})
    print('COMMITTED_UNEXPECTEDLY')
except g.GovernanceError as e:
    g.fail_closed(e, gov)
