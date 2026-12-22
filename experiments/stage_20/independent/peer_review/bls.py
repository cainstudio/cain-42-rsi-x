import sys; sys.path[:0]=['/root/stage20-recheck/snapA/beacon']; import drand19 as D
b=D.fetch(int(sys.argv[1])); print('round',b['round'],'relays',len(b['relays_agreeing'])); print('hash',D.check_hash(b),'BLS genuine',D.check_bls(b))
import hashlib,os
sg=b['signature'][:-2]+('00' if b['signature'][-2:]!='00' else '01'); f={**b,'signature':sg,'randomness':hashlib.sha256(bytes.fromhex(sg)).hexdigest()}
try: r=D.check_bls(f)
except Exception as e: r='rejected: '+type(e).__name__
print('forged: hash check',D.check_hash(f),'| BLS check',r); print('wrong round BLS',D.check_bls({**b,'round':b['round']+1}))
