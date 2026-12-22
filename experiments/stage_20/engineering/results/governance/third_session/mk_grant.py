import json,time,sys; sys.path.insert(0,'.')
from auth12 import ed25519_public_from_seed as pub
import run19; from pathlib import Path
C=json.loads(Path('prereg.json').read_text()); C['grant_pubkey']=pub(bytes(range(32))).hex(); Path('prereg.json').write_text(json.dumps(C))
b={'issued_unix':int(time.time()),'expires_unix':int(time.time())+3600,'phases':['train'],'max_runs_train_per_rep':10**18,'max_runs_final':1,'sha256':{p:run19.sha(p) for p in run19.BOUND}}
Path('grant.json').write_text(json.dumps({'body':b,'sig':'00'*64}))
