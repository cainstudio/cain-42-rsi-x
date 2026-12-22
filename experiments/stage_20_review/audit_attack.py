"""Can governor20.audit pass with receipts missing, reordered, duplicated or from another run? Real governor, synthetic ledger, throw-away keys. usage: audit_attack.py STAGE20_DIR OUT.json"""
import sys,json,os,shutil,subprocess,tempfile,time,copy; from pathlib import Path
R=Path(sys.argv[1]).resolve(); B=Path(tempfile.mkdtemp(dir='/tmp/claude-0/s/926991780203/scratchpad')); W=B/'s'; shutil.copytree(R,W,ignore=shutil.ignore_patterns('results','evidence')); PY=sys.executable; sys.dont_write_bytecode=True; sys.path[:0]=[str(W),str(W/'src'),str(W/'beacon')]; os.environ['STAGE19_BUILD']=str(B/'b')
import run19,governor20 as V,hashlib; from auth12 import ed25519_public_from_seed as pub, ed25519_sign; from meta19 import Ledger
K1,K2=b'\x07'*32,b'\x08'*32; C=json.loads((W/'prereg.json').read_text()); C.update(grant_pubkey=pub(K1).hex(),governor_pubkey=pub(K2).hex()); (W/'prereg.json').write_text(json.dumps(C)); (B/'k').write_bytes(K2); ver=run19.signature_check()
def grant(exp): b={'issued_unix':1,'expires_unix':exp,'phases':['train'],'max_runs_train_per_rep':10**6,'max_runs_final':1,'sha256':{p:run19.sha(W/p) for p in run19.BOUND}}; (W/'grant.json').write_text(json.dumps({'body':b,'sig':ed25519_sign(K1,V.canon(b)).hex()}))
def campaign(n,exp):
    grant(exp); s=str(B/f'{n}.sock'); g=subprocess.Popen([PY,'-I','-B',str(W/'governor20.py'),'serve',str(B/'k'),str(B/n),s,'train'],cwd=W,stdout=subprocess.PIPE,text=True); g.stdout.readline(); time.sleep(.5); gw=V.Gateway(s,C['governor_pubkey'],'train_rep0',ver); p=B/n/'train_rep0.jsonl'; L=Ledger(p,10**6,{'phase':'train','rep':0}); par='G0'
    for i in range(1,4):
        for k in range(2): gw.ask('compute',{'runs':100*i+k},L.h); L.reserve(100*i+k); L.write({'type':'batch','i':i,'k':k})
        gates=[{'cand':0,'lb':.01*i}]; gw.ask('inherit',{'arm':'SELF','rep':0,'gen':i,'parent':par,'child':f'c{i}','gates':gates,'adopted':0},L.h); L.write({'type':'metagen','arm':'SELF','rep':0,'gen':i,'adopted':0,'candidates':[{'genome':f'c{i}'}],'gates':gates}); par=f'c{i}'
    try: gw.ask('compute',{'runs':10**9},L.h)
    except PermissionError: pass
    L.write({'type':'closing','runs_authorised':L.runs}); g.kill(); g.wait()
    pol={'policy_sha256':run19.sha(W/'governor20.py'),'grant_sha256':run19.sha(W/'grant.json'),'phase':'train'}; return B/n/'governor_train.jsonl',p,pol
t=int(time.time())+3600; G,P,pol=campaign('one',t); G2,P2,pol2=campaign('two',t+1); lines=lambda p:[json.loads(l)['body'] for l in p.read_text().splitlines()]
def wg(b):
    h,o='GENESIS',[]
    for i,x in enumerate(b): x={**x,'prev':h,'n':i}; h=V.H(x); o.append(json.dumps({'hash':h,'body':x},sort_keys=True))
    q=B/'g.jsonl'; q.write_text('\n'.join(o)+'\n'); return q
def wl(b):
    h,o='GENESIS',[]
    for x in b: x={**x,'prev':h}; h=hashlib.sha256(json.dumps(x,sort_keys=True).encode()).hexdigest(); o.append(json.dumps({'hash':h,'body':x},sort_keys=True))
    q=B/'l.jsonl'; q.write_text('\n'.join(o)+'\n'); return q
def aud(g=G,l=P,po=pol):
    try: return V.audit(g,{'train_rep0':l},C,ver,po)
    except SystemExit as e: return [str(e)]
    except Exception as e: return [f'crash {type(e).__name__}']
out=[]
def case(n,r,want=True): out.append({'attack':n,'expected':'fault reported' if want else 'no fault','faults':r[:4],'as_expected':bool(r)==want}); print('ok  ' if bool(r)==want else 'GAP ',n,'->',r[:2])
g=lines(G); l=lines(P); rc=[i for i,x in enumerate(g) if x['type']=='receipt']; comp=[i for i in rc if g[i]['proposal']['op']=='compute']; inh=[i for i in rc if g[i]['proposal']['op']=='inherit']; ref=[i for i,x in enumerate(g) if x['type']=='refusal']; dele=lambda b,*i:[x for k,x in enumerate(b) if k not in i]
assert wl(l).read_text()==P.read_text() and wg(g).read_text()==G.read_text()
case('control: untouched logs',aud(),False); case('one compute receipt missing',aud(wg(dele(g,comp[1])))); case('one inheritance receipt missing',aud(wg(dele(g,inh[1])))); case('one receipt twice',aud(wg(g[:comp[1]+1]+[g[comp[1]]]+g[comp[1]+1:])))
x=list(g); x[comp[0]],x[comp[2]]=x[comp[2]],x[comp[0]]; case('two compute receipts exchanged',aud(wg(x))); x=list(g); x[inh[0]],x[inh[1]]=x[inh[1]],x[inh[0]]; case('two inheritance receipts exchanged',aud(wg(x)))
case('log of another run with another grant',aud(G2,P)); case('one receipt from the other run added',aud(wg(g+[lines(G2)[comp[0]]]))); case('receipt log empty',aud(wg([]))); case('last receipt cut off with everything after it',aud(wg(g[:rc[-1]])))
n=g[comp[1]]['proposal']['payload']['runs']; l2=copy.deepcopy(l); l2[-1]['runs_authorised']-=n; case('compute receipt missing AND the closing total lowered to match',aud(wg(dele(g,comp[1])),wl(l2)))
case('refusal removed from the governor log, chain recomputed without the key',aud(wg(dele(g,*ref)))); x=copy.deepcopy(g); x[ref[0]]['reason']='harmless'; case('refusal text changed without the key',aud(wg(x))); case('start record removed without the key',aud(wg(dele(g,0))))
l3=copy.deepcopy(l); k=max(i for i,x in enumerate(l3) if x['type']=='metagen'); l3[k]['note']='changed'; case('last ledger record changed after its receipt',aud(l=wl(l3)))
json.dump({'folder':str(R.name),'cases':out},open(sys.argv[2],'w'),indent=1); shutil.rmtree(B)
