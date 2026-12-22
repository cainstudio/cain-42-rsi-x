import sys,json,hashlib,os,tempfile,time; from pathlib import Path
sys.dont_write_bytecode=True; S='/root/stage20-recheck/anon1/experiments/stage_20'; sys.path[:0]=[S,S+'/src',S+'/beacon']
import checks19 as K, drand19 as D
now=D.round_at(time.time())-20; g1,g2=D.fetch(now),D.fetch(now+3); pre='ab'*32
def go(a,b,key=None):
    t,r=Path(tempfile.mkdtemp()),Path(tempfile.mkdtemp()); (t/'train_beacon.json').write_text(json.dumps(a)); (r/'beacon.json').write_text(json.dumps(b)); key=key or hashlib.sha256(bytes.fromhex(b['randomness'])+bytes.fromhex(pre)).hexdigest(); return K.beacons_ok(t,r,{'train_round':now},{'round':now+3},pre,key)
def forge(z): s=os.urandom(96).hex(); return {**z,'signature':s,'randomness':hashlib.sha256(bytes.fromhex(s)).hexdigest()}
print('genuine pair',go(g1,g2)); print('forged training',go(forge(g1),g2)); print('forged final',go(g1,forge(g2))); print('genuine signature of another round, relabelled',go({**g2,'round':now},g2)); print('wrong key',go(g1,g2,'00'*32))
