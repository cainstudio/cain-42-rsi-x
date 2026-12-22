"""Does the governor change results? One replicate of the real engine, small T: governed through run19.py, and ungoverned with the plain ledger, same header and seeds. Throw-away keys. usage: gov_identity.py T"""
import sys,json,os,subprocess,shutil,time,hashlib; from pathlib import Path
R=Path('/root/stage20-recheck/gov3/experiments/stage_20'); T=int(sys.argv[1]); B=Path('/root/stage20-recheck/gov_identity'); shutil.rmtree(B,ignore_errors=True); B.mkdir(); W=B/'s'; shutil.copytree(R,W,ignore=shutil.ignore_patterns('results','evidence')); PY='/root/stage20/venv/bin/python'; sys.dont_write_bytecode=True
sys.path[:0]=[str(W),str(W/'src'),str(W/'beacon')]; import run19,drand19 as D,governor20 as V; from auth12 import ed25519_public_from_seed as pub, ed25519_sign
now=int(time.time()); rnd=1
while D.round_time(rnd*2)<now-3600: rnd*=2
K1,K2=b'\x07'*32,b'\x08'*32; C=json.loads((W/'prereg.json').read_text()); C.update(T=T,train_round=rnd,mechanism_replicates=0,grant_pubkey=pub(K1).hex(),governor_pubkey=pub(K2).hex()); (W/'prereg.json').write_text(json.dumps(C)); (B/'k').write_bytes(K2)
body={'issued_unix':1,'expires_unix':now+86400,'phases':['train'],'max_runs_train_per_rep':10**12,'max_runs_final':1,'sha256':{p:run19.sha(W/p) for p in run19.BOUND}}; (W/'grant.json').write_text(json.dumps({'body':body,'sig':ed25519_sign(K1,V.canon(body)).hex()}))
env={**os.environ,'STAGE19_THREADS':'2','STAGE20_GOVERNOR':str(B/'g.sock')}; O=W/'results/train'; O.mkdir(parents=True)
g=subprocess.Popen([PY,'-I','-B',str(W/'governor20.py'),'serve',str(B/'k'),str(W/'results/governor'),str(B/'g.sock'),'train'],cwd=W,stdout=open(B/'gov.txt','w'),stderr=subprocess.STDOUT)
while not (B/'g.sock').exists() and g.poll() is None: time.sleep(.1)
a=subprocess.Popen([PY,'-I','-B',str(W/'run19.py'),'train',str(O),'0'],cwd=W,env=env,stdout=open(B/'a.txt','w'),stderr=subprocess.STDOUT); L=O/'train_rep0.jsonl'
while a.poll() is None and not (L.exists() and L.stat().st_size>100): time.sleep(.2)
h=json.loads(L.open().readline())['body']; print('header',h,flush=True)
code="""
import sys,json,os;W=sys.argv[1];sys.path[:0]=[W,W+'/src',W+'/beacon'];os.environ['STAGE19_BUILD']=sys.argv[4]
import run19,families19 as F;from meta19 import Ledger,train_replicate;from control19 import nonmeta
h=json.loads(sys.argv[3]);led=Ledger(sys.argv[2],10**12,h);T=int(sys.argv[5]);train_replicate(0,T,F.dev_families(),led,h['train_salt'],mechanisms=False,report=lambda o:None);nonmeta(0,T,F.dev_families(),led,h['train_salt'])"""
(B/'bld').mkdir(); hd={k:v for k,v in h.items() if k not in ('prev','type','max_runs')}; b=subprocess.Popen([PY,'-I','-B','-c',code,str(W),str(B/'plain.jsonl'),json.dumps(hd),str(B/'bld'),str(T)],env=env,stdout=open(B/'b.txt','w'),stderr=subprocess.STDOUT)
rc=(a.wait(),b.wait()); g.kill(); x=L.read_text().splitlines(); y=(B/'plain.jsonl').read_text().splitlines()
print('exit codes',rc,'records governed',len(x),'plain',len(y)); last=json.loads(x[-1])['body']['type']; print('last governed record',last,'| all before it byte-identical:',x[:-1]==y); print('first difference',next((i for i,(p,q) in enumerate(zip(x,y)) if p!=q),None)); print('seconds',round(time.time()-now))
