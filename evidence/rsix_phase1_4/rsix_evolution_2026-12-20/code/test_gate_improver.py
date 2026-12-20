#!/usr/bin/env python3
import json, os, sys, copy
sys.path.insert(0, os.path.dirname(__file__))
import gate_improver as GI
import promotion_gate_v2 as G

fails=0
def check(n,c):
    global fails
    print(('PASS ' if c else 'FAIL ')+n)
    if not c: fails+=1

policy = {
  'candidate':'X','generation':0,'alpha':0.05,
  'criteria':[
    {'id':'beats_matched','kind':'superiority','contrast':'H1','delta':0.05},
    {'id':'beats_cache','kind':'superiority','contrast':'H3_cache','delta':0.05},
    {'id':'unseen_transfer_ni','kind':'noninferiority','contrast':'H6_unseen','delta':0.05,'tag':'unseen'},
    {'id':'cost','kind':'cost_ratio','compute_key':'compute','candidate':'X','reference':'MATCHED','max_ratio':1.10},
    {'id':'verification','kind':'verification'},
    {'id':'repro','kind':'reproducibility','min_rerun':4},
  ]
}
# decision with transfer failure
decision = {'decision':'REJECT','failed':['unseen_transfer_ni'],
  'criteria':[{'id':'unseen_transfer_ni','kind':'noninferiority','passed':False,'reason':'LCB95 -0.2 vs -0.05'}]}

diag = GI.diagnose(decision)
check('diagnoses failure', diag['failed_count']==1 and diag['reasons'][0]['kind']=='noninferiority')
nextp = GI.improve_policy(policy, decision)
check('generation increments', nextp['generation']==1)
check('parent hash recorded', 'parent_policy_hash' in nextp)
check('policy hash recorded', 'policy_hash' in nextp)
check('does not loosen delta', nextp['criteria'][0]['delta']==0.05)
# lint-driven addition
policy2 = {'candidate':'X','generation':0,'alpha':0.05,'criteria':[{'id':'beats_matched','kind':'superiority','contrast':'H1','delta':0.05}]}
decision2 = G.decide(policy2, {'n_worlds':32,'contrasts':{'H1':{'mean':0.2,'p_boot':0.001,'one_sided_lcb95':0.1}}, 'compute':{'X':1,'MATCHED':1}}, None)
check('lint catches missing criteria', decision2['decision']=='REJECT' and len(decision2['policy_lint_errors'])>0)
next2 = GI.improve_policy(policy2, decision2)
check('improver produces next generation', next2['generation']==1)
# tightening resource budget
policy3 = copy.deepcopy(policy)
policy3['criteria'].append({'id':'resources','kind':'resource_budget','latency_ms':1000,'memory_mb':256,'tokens':0})
decision3 = {'decision':'PROMOTE','failed':[],'criteria':[]}
next3 = GI.improve_policy(policy3, decision3, observed_resources={'latency_ms':100,'memory_mb':64,'tokens':0})
res = [c for c in next3['criteria'] if c['id']=='resources'][0]
check('tightens latency budget when slack is large', res['latency_ms'] < 1000)
check('does not exceed observed', res['latency_ms'] >= 100)

# generation record
rec = GI.generation_record(1, nextp, decision)
check('record has hashes/decision', rec['decision']=='REJECT' and 'policy_hash' in rec)

print(f"\n{'ALL PASS' if fails==0 else str(fails)+' FAIL'}")
sys.exit(1 if fails else 0)
