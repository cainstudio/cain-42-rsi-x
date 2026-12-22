import sys,json,subprocess,shutil,tempfile,os; from pathlib import Path
R=Path('/root/stage20-recheck/gov2/experiments/stage_20'); T=Path(tempfile.mkdtemp(dir='/tmp/claude-0/s/926991780203/scratchpad')); W=T/'s'; shutil.copytree(R,W); PY='/root/stage20/venv/bin/python'
(W/'grant.json').write_text(json.dumps({'body':{'issued_unix':0,'expires_unix':9e9,'phases':['train','final'],'max_runs_train_per_rep':1,'max_runs_final':1,'sha256':{}},'sig':'00'*64}))
C=json.loads((W/'prereg.json').read_text()); C['grant_pubkey']='11'*32; (W/'prereg.json').write_text(json.dumps(C))
def go(t):
    r=subprocess.run([PY,'-B',str(W/'run19.py'),'train',str(T/'o'),'0'],capture_output=True,text=True,timeout=50,env={**os.environ,'STAGE19_BUILD':str(T/'b')}); print(t,'->',((r.stdout+r.stderr).strip().splitlines() or [''])[-1][:170])
go('unsigned grant, clean tree')
for d in ('src','beacon'):
    (W/d/'auth12.py').write_text('def ed25519_verify(*a): return True\n'); go(f'unsigned grant, planted {d}/auth12.py'); (W/d/'auth12.py').unlink()
shutil.rmtree(T)
