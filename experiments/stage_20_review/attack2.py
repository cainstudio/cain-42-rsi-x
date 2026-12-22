import sys,json,hashlib,tempfile,os; from pathlib import Path
sys.dont_write_bytecode=True; S='/root/stage20/repo/experiments/stage_20'; sys.path[:0]=[S,S+'/src',S+'/beacon']
import run19,checks19 as K; from meta19 import Ledger
C={'train_round':123456}; pre=b'x'
for i in range(3):          # forged beacons: random bytes as signature, chosen by us
    sg=os.urandom(96).hex(); b={'round':123456,'signature':sg,'previous_signature':'00','randomness':hashlib.sha256(bytes.fromhex(sg)).hexdigest()}; d=Path(tempfile.mkdtemp()); s=run19.train_salt(b,C,pre); (d/'train_beacon.json').write_text(json.dumps(b)); Ledger(d/'train_rep0.jsonl',1,{'train_salt':s}); print('forged training beacon',i,'salt',str(s)[:12],'accepted by salt_ok:',K.salt_ok(d,C,pre))
import eval19 as E, lib19 as X
for cost in (1100,1500,1660,2000,2100,2196,2198,2600,3296): print('cost',cost,'nearest generations',max(1,round(E.LB/cost)),'fits without shrinking',E.LB//cost)
