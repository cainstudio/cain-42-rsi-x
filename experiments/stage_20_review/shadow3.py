"""Correction of shadow.py: that test gave the grant an empty hash list, so it never reached the signature check. Here the hashes are complete and only the signature is invalid."""
import sys,json,subprocess,shutil,tempfile,os,time; from pathlib import Path
R=Path('/root/stage20-recheck/gov3/experiments/stage_20'); T=Path(tempfile.mkdtemp(dir='/tmp/claude-0/s/926991780203/scratchpad')); W=T/'s'; shutil.copytree(R,W); PY='/root/stage20/venv/bin/python'
C=json.loads((W/'prereg.json').read_text()); C['grant_pubkey']='11'*32; (W/'prereg.json').write_text(json.dumps(C)); sys.dont_write_bytecode=True; sys.path[:0]=[str(W),str(W/'src')]; import run19
now=int(time.time()); (W/'grant.json').write_text(json.dumps({'body':{'issued_unix':now,'expires_unix':now+3600,'phases':['train','final'],'max_runs_train_per_rep':1,'max_runs_final':1,'sha256':{f:run19.sha(W/f) for f in run19.BOUND}},'sig':'00'*64}))
code="import sys;sys.path[:0]=[sys.argv[1],sys.argv[1]+'/src'];import run19;run19.grant('train');print('GATE OPEN')"
def go(t):
    r=subprocess.run([PY,'-I','-B',str(W/'run19.py'),'train',str(T/'o'),'0'],capture_output=True,text=True,timeout=50,env={**os.environ,'STAGE19_BUILD':str(T/'b')}); print(t,'->',((r.stdout+r.stderr).strip().splitlines() or [''])[-1][:170])
go('complete hashes, zero signature, clean tree')
for d in ('src','beacon'):
    if not (W/d).is_dir(): continue
    (W/d/'auth12.py').write_text('def ed25519_verify(*a): return True\n'); go(f'the same, planted {d}/auth12.py'); (W/d/'auth12.py').unlink()
shutil.rmtree(T)
