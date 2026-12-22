import sys,json,tempfile; from pathlib import Path; sys.dont_write_bytecode=True
S='/root/stage20-recheck/gov3/experiments/stage_20'; sys.path[:0]=[S,S+'/src']; import checks19 as K,inspect
src=Path(S+'/checks19.py').read_text(); i=src.find('compute_ok(Path(run)'); print('call:',src[i:i+330])
C=json.load(open(S+'/prereg.json')); p=Path(tempfile.mkdtemp())/'r'; p.write_text(json.dumps(['C',0,'f',0,.1,13184,1e6,1,8,['m','m'],'1'])+'\n'); F=[{'used':13000,'runs':13000*3296,'ops':1.}]
for m in (1,4): 
    try: print('arm C spent 4x its budget; arms.json says multiple',m,'-> compute_ok',K.compute_ok(p,F,C,{'C':m}))
    except Exception as e: print(m,type(e).__name__,e)
