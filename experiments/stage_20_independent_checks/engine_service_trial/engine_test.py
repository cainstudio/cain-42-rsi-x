"""Engine service: identical numbers and attacks. usage: python3 -B engine_test.py STAGE20_COPY OUT.json PART   parts: control lineage attacks"""
import sys, os, json, time, hashlib, threading, subprocess, tempfile, secrets, socket, struct, resource
from pathlib import Path
D=Path(sys.argv[1]).resolve(); sys.path[:0]=[str(D),str(D/"src"),str(D/"beacon")]; T=Path(tempfile.mkdtemp(prefix="engt-")); PART=sys.argv[3]; os.environ["STAGE19_BUILD"]=str(T)
import auth12, engine20 as N, governor20 as GV, lib19 as X, families19 as F, meta19, control19
seed=b"\x07"*32; pub=auth12.ed25519_public_from_seed(seed); pol={"policy_sha256":"p","grant_sha256":"g"}; R=[]; local=(X.run,X.truth); X.LOCAL_truth=X.truth; LG=T/"engine.jsonl"; GL=[]
def rec(n,ok,o): R.append({"check":n,"ok":bool(ok),"observed":str(o)[:300]}); print("ok  " if ok else "FAIL",n,"|",str(o)[:170],flush=True)
def server(sock):
    V=N.Service(X,pub,auth12.ed25519_verify,pol,"train",LG); l=socket.socket(socket.AF_UNIX); l.bind(sock); l.listen(64)
    while True: c,_=l.accept(); threading.Thread(target=V.client,args=(c,),daemon=True).start()
K=0
def receipt(runs,ledger="train_rep0",op="compute",ttl=60,key=seed,p_=None):
    global K; K+=1; p={"op":op,"ledger":ledger,"nonce":secrets.token_hex(16),"ledger_head":"h","payload":{"runs":runs}}; now=int(time.time())
    r={"receipt_id":f"train-{K}","op":op,"ledger":ledger,"nonce":p["nonce"],"payload_sha256":GV.H(p["payload"]),"ledger_head":"h","issued_unix":now-(20 if ttl<0 else 0),"expires_unix":now+ttl,"uses":1,**pol}; return {"receipt":r,"sig":auth12.ed25519_sign(key,GV.canon(r)).hex()},p
sk=str(T/"s"); child=os.fork()
if child==0: server(sk); os._exit(0)
while not os.path.exists(sk): time.sleep(.05)
time.sleep(.2); C=N.Client(sk,X)
def go(kind,service,out):
    X.run,X.truth=(C.run,C.truth) if service else local; n=[0]; app=[]
    class Stop(BaseException): pass
    class L(meta19.Ledger):
        def reserve(s,q):
            n[0]+=1
            if kind=="lineage" and n[0]>3: raise Stop
            super().reserve(q)
            if service: a,p=receipt(q); C.fund(a,p); app.append(q)
    led=L(out,10**10,{"rep":0,"test":True}); t=time.time()
    try: control19.nonmeta(0,100,F.dev_families(),led,"probe-salt") if kind=="control" else meta19.train_replicate(0,1000,F.dev_families(),led,"probe-salt",mechanisms=False,report=lambda o:None)
    except Stop: pass
    X.run,X.truth=local; return hashlib.sha256(out.read_bytes()).hexdigest(),time.time()-t,app
if PART in("control","lineage"):
    a,ta,_=go(PART,False,T/"a.jsonl"); b,tb,app=go(PART,True,T/"b.jsonl"); C.main.close(); time.sleep(.3); W=[x for x in N.read(LG) if x["type"]=="work"]
    rec(f"{PART}: ledger through the service is byte-identical",a==b,f"{a[:16]} = {b[:16]}; {ta:.1f}s direct, {tb:.1f}s through the service, {len((T/'a.jsonl').read_text().splitlines())} records")
    rec(f"{PART}: work booked equals work approved",sorted(x["spent"] for x in W)==sorted(app),f"{[x['spent'] for x in W]} of {app}")
else:
    f0=F.dev_families()[0]; job=lambda b=50.0,t=20,g=0,s=1,st=0:(f0,s,b,t,st,0,g); G0=X.genome()
    def tr(fn):
        try: fn(); return None
        except (PermissionError,ValueError,EOFError,OSError) as e: return f"{type(e).__name__}: {e}"
    e=tr(lambda:C.run([G0],[job()])); rec("compute without a receipt",e and "Permission" in e,e)
    a,p=receipt(100); C.fund(a,p); C.run([G0],[job()]); e=tr(lambda:C.run([G0],[job()])); rec("second job beyond the approved amount",e and "exceeded" in e,e); C.run([G0],[job(20.0,10)]); rec("control: work within the rest still runs",True,"ran")
    z={}
    z["same receipt again"]=tr(lambda:C.fund(a,p)); q=json.loads(json.dumps(p)); q["payload"]["runs"]=10**9; a2,p2=receipt(5); z["larger amount in proposal"]=tr(lambda:C.fund(a2,{**p2,"payload":{"runs":10**9}})); a3=json.loads(json.dumps(a2)); a3["receipt"]["receipt_id"]="new"; z["changed receipt id"]=tr(lambda:C.fund(a3,p2))
    z["other key"]=tr(lambda:C.fund(*receipt(5,key=b"\x01"*32))); z["expired"]=tr(lambda:C.fund(*receipt(5,ttl=-10))); z["inheritance receipt"]=tr(lambda:C.fund(*receipt(5,op="inherit"))); z["zero"]=tr(lambda:C.fund(*receipt(0))); z["negative"]=tr(lambda:C.fund(*receipt(-5))); z["true"]=tr(lambda:C.fund(*receipt(True)))
    rec("replayed, altered, forged, expired, foreign and odd receipts",all(z.values()),z)
    z={}
    for k,j in {"budget nan":job(float("nan")),"budget negative":job(-1e9),"budget inf":job(float("inf")),"truth negative":job(50.0,-10**6),"genome index":job(g=7),"start index":job(st=10**6),"start negative":job(st=-5)}.items(): C.fund(*receipt(1000)); z[k]=tr(lambda:C.run([G0],[j]))
    for k in (0,-5): z[f"truth n {k}"]=tr(lambda:C.truth(f0,1,k,X.prog("m")))
    rec("malformed work",all(z.values()),z)
    C.fund(*receipt(1000)); res=[]; th=[threading.Thread(target=lambda:res.append(tr(lambda:C.truth(f0,1,300,X.prog("m"))))) for _ in range(12)]; [t.start() for t in th]; [t.join() for t in th]; rec("12 threads race for more than approved",res.count(None)==3,f"{res.count(None)} x 300 ran of 1000 approved")
    c=socket.socket(socket.AF_UNIX); c.connect(sk); c.sendall(struct.pack("<II",1<<30,1<<30)+b"x"*100); c.close(); c=socket.socket(socket.AF_UNIX); c.connect(sk); c.sendall(struct.pack("<II",5,0)+b"[1,2]"); c.close(); C.fund(*receipt(100)); rec("broken messages; service still works",tr(lambda:C.run([G0],[job()])) is None,"works")
    C.fund(*receipt(100)); C2=N.Client(sk,X); C2.token="0"*32; e=tr(lambda:C2.run([G0],[job()])); rec("another client guesses a token",e,e)
    used=receipt(50); C.fund(*used); os.kill(child,9); os.waitpid(child,0); os.unlink(sk); child=os.fork()
    if child==0: server(sk); os._exit(0)
    while not os.path.exists(sk): time.sleep(.05)
    time.sleep(.3); C=N.Client(sk,X); e=tr(lambda:C.fund(*used)); rec("receipt used again after the service was killed",e and "already used" in e,e)
    L=LG.read_text().splitlines(); (T/"cut").write_text("\n".join(L[:3]+L[4:])+"\n")
    try: N.read(T/"cut"); ok=False
    except SystemExit as x: ok=str(x)
    rec("entry removed from the engine log",ok,ok)
    resource.prlimit(child,resource.RLIMIT_FSIZE,(LG.stat().st_size+50,resource.RLIM_INFINITY)); C.main=C.conn(); e=tr(lambda:C.fund(*receipt(10))); time.sleep(.3); d=os.waitpid(child,os.WNOHANG)[0]; rec("disk full: no computing without a log",e and d==child,f"{e}; service ended: {d==child}")
try: os.kill(child,9)
except OSError: pass
json.dump(R,open(sys.argv[2],"w"),indent=1)
