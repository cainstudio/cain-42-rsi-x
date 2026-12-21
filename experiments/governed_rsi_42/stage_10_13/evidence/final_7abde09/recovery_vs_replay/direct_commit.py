import sys
sys.path.insert(0, '/root/stage10_13/repo/experiments/governed_rsi_42/stage_10_13/src')
import gen_governor as g
gov=None
try:
    gov = g.Governor('/root/stage10_13/runs/final_7abde09/recovery_vs_replay/out')
    gov.commit('G1','commit_generation',1,'generations/G1',{'lineage.json':'forged'})
except g.GovernanceError as e:
    g.fail_closed(e, gov)
