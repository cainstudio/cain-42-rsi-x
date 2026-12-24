import sys,copy,json,statistics as st,time,os; sys.path.insert(0,'/w/pub'); os.chdir('/w/pub')
from improver.evaluation_engine.evaluator import evaluate_policy as ev
import run_rsix as R
g0=R.baseline_policy(); S=[f'RSIX-2026-12-18_meta_test_final_{k}' for k in range(30)]
def y(p,n): return sum(ev(p,s,dev_per_domain=3,seeds=[7,8])['improvement'] for s in S[:n])/n
b10,b30=y(g0,10),y(g0,30); out={'base_10':b10,'base_30':b30}
c=copy.deepcopy(g0); out['exact_copy_delta']=y(c,10)-b10
c=copy.deepcopy(g0); c['operator_weights']=dict(reversed(list(c['operator_weights'].items()))); out['operator_order_reversed_delta']=y(c,10)-b10
c=json.loads(json.dumps(g0,sort_keys=True)); out['json_sorted_keys_delta']=y(c,10)-b10
c=json.loads(json.dumps(g0)); out['json_round_trip_delta']=y(c,10)-b10
c=copy.deepcopy(g0); c['note']='x'; out['unused_field_added_delta']=y(c,10)-b10
T=time.time(); d=[]
while time.time()-T<65: c=copy.deepcopy(g0); c['id']=f'r30_{len(d)}'; d.append(y(c,30)-b30)
out['rename_30_episodes']=dict(copies=len(d),mean=st.mean(d),sd=st.pstdev(d),min=min(d),max=max(d),share_abs_ge_0_005247=sum(abs(x)>=.005247 for x in d)/len(d)); print(json.dumps(out,indent=1))
