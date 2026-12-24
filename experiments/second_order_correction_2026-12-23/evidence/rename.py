import sys,copy,json,statistics as st,time; sys.path.insert(0,'/w/pub'); import os; os.chdir('/w/pub')
from improver.evaluation_engine.evaluator import evaluate_policy as ev
import run_rsix as R, re
src=open('run_rsix.py').read(); salt=re.search(r'salt\s*=\s*["\']([^"\']+)',src)
g0=R.baseline_policy(); T=time.time(); 
def y(pol,s): return ev(pol,s,dev_per_domain=3,seeds=[7,8])['improvement']
SALT=salt[1]; S=[f'{SALT}_meta_test_final_{k}' for k in range(10)]
base=[y(g0,s) for s in S]; print('base',base[0],sum(base)/10)
d=[]; n=0
while time.time()-T<75:
    p=copy.deepcopy(g0); p['id']=f'renamed_{n}'; n+=1; d.append(sum(y(p,s) for s in S)/10-sum(base)/10)
print(json.dumps({'renamed_copies':n,'mean_delta':st.mean(d),'sd':st.pstdev(d),'min':min(d),'max':max(d),'share_abs_ge_0.0098':sum(abs(x)>=0.009782 for x in d)/n,'share_ge_0.0425':sum(x>=0.04248 for x in d)/n}))
