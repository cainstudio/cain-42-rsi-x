import sys,json,hashlib,os,tempfile; from pathlib import Path
sys.dont_write_bytecode=True; S='/root/stage20/repo/experiments/stage_20'; sys.path[:0]=[S,S+'/src']
import checks19 as K, run19; C=json.load(open(S+'/prereg.json'))
def row(a,runs,ops=1000,gens=2): return json.dumps([a,None,'f',0,.1,runs,ops,1,gens,['m','m'],'1'])
def rows(L): p=Path(tempfile.mkdtemp())/'r'; p.write_text('\n'.join(L)+'\n'); return p
F=[{'used':13000,'runs':13000*3296,'ops':1.}]; m={'A':1}
for t,L,f in (('normal',[row('A',3296)],F),('one run over',[row('A',3297)],F),('zero runs',[row('A',0)],F),('NaN runs',[row('A',float('nan'))],F),('null runs',[row('A',None)],F),('half budget unused',[row('A',1660,gens=1)],F),('zero node operations',[row('A',3296,ops=0)],F),('training over T',[row('A',3296)],[{**F[0],'used':13201}]),('no training records',[row('A',3296)],[])):
    try: r=K.compute_ok(rows(L),f,C,m)
    except Exception as e: r='raises '+type(e).__name__
    print('compute_ok | %-22s -> %s'%(t,r))
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def d(): return Path(tempfile.mkdtemp())
def led(p,x): Path(p).write_text(x)
def st(o,e,n='train_rep0',**k): run19.attempt(o,event=e,what=n,**k)
N=['train_rep0']
o=d(); st(o,'start'); led(o/'train_rep0.jsonl','a'); st(o,'end',sha256=sha(o/'train_rep0.jsonl')); print('attempts | honest single run ->',K.attempts_ok(o,N))
o=d(); st(o,'start'); st(o,'start'); led(o/'train_rep0.jsonl','a'); st(o,'end',sha256=sha(o/'train_rep0.jsonl')); print('attempts | retry, failed ledger not kept ->',K.attempts_ok(o,N))
led(o/'failed_train_rep0_1.jsonl',''); print('attempts | same with an EMPTY failed ledger ->',K.attempts_ok(o,N))
o=d(); st(o,'start'); led(o/'train_rep0.jsonl','bad'); st(o,'end',sha256=sha(o/'train_rep0.jsonl')); os.remove(o/'attempts.jsonl'); st(o,'start'); led(o/'train_rep0.jsonl','better'); st(o,'end',sha256=sha(o/'train_rep0.jsonl')); print('attempts | log deleted, run repeated ->',K.attempts_ok(o,N))
o=d(); o2=d(); st(o2,'start'); st(o,'start'); led(o/'train_rep0.jsonl','a'); st(o,'end',sha256=sha(o/'train_rep0.jsonl')); print('attempts | extra run in another folder ->',K.attempts_ok(o,N))
