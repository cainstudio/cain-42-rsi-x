import json, hashlib, hmac, os, sqlite3, time
from pathlib import Path

def _canon(obj): return json.dumps(obj, sort_keys=True, separators=(',',':')).encode()
def _sha(b:bytes): return hashlib.sha256(b).hexdigest()

def _load_key():
    path=os.environ.get('CAIN42_TRUSTED_AUTH_KEY_PATH','/etc/cain42_auth.key')
    p=Path(path)
    if not p.exists(): raise PermissionError(f'trusted_key_not_found:{path}')
    b=p.read_bytes().strip()
    if len(b)<16: raise PermissionError('trusted_key_too_short')
    return b

def _ledger_path():
    return os.environ.get('CAIN42_TRUSTED_LEDGER_PATH','/var/lib/cain42/auth_ledger.db')

def _conn(path):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    c=sqlite3.connect(path, timeout=10, isolation_level=None)
    c.execute('PRAGMA journal_mode=WAL'); c.execute('PRAGMA synchronous=FULL')
    # compatible with campaign4f10 ledger schema (no target_state column)
    c.execute("""CREATE TABLE IF NOT EXISTS authorizations (
      auth_id TEXT PRIMARY KEY, experiment_id TEXT NOT NULL, operation TEXT NOT NULL, config_hash TEXT NOT NULL, source_commit TEXT NOT NULL,
      scope TEXT NOT NULL, max_budget REAL NOT NULL, expires_utc_epoch REAL NOT NULL, consumed_at_utc_epoch REAL, consumed_by TEXT, revoked INTEGER NOT NULL DEFAULT 0)""")
    return c

def verify_signature(record, key):
    body={k:v for k,v in record.items() if k!='signature'}
    return hmac.compare_digest(str(record.get('signature','')), hmac.new(key,_canon(body),hashlib.sha256).hexdigest())

def authorize_and_consume(record, *, operation, experiment_id, config_hash, source_commit, target_state, now_utc=None, consumer='rsix'):
    key=_load_key()
    if not verify_signature(record,key):
        return {'ok':False,'error':'invalid_signature'}
    # also require record to bind target_state (signed) even if ledger schema doesn't store it
    if record.get('target_state') != target_state:
        return {'ok':False,'error':'binding_mismatch:target_state'}
    now=time.time() if now_utc is None else float(now_utc)
    c=_conn(_ledger_path())
    try:
        c.execute('BEGIN IMMEDIATE')
        row=c.execute('SELECT auth_id,experiment_id,operation,config_hash,source_commit,scope,max_budget,expires_utc_epoch,consumed_at_utc_epoch,consumed_by,revoked FROM authorizations WHERE auth_id=?',(record.get('auth_id'),)).fetchone()
        if not row: c.execute('ROLLBACK'); return {'ok':False,'error':'unknown_auth_id'}
        cols=['auth_id','experiment_id','operation','config_hash','source_commit','scope','max_budget','expires_utc_epoch','consumed_at_utc_epoch','consumed_by','revoked']
        d=dict(zip(cols,row))
        if d['revoked']: c.execute('ROLLBACK'); return {'ok':False,'error':'revoked'}
        if d['consumed_at_utc_epoch'] is not None: c.execute('ROLLBACK'); return {'ok':False,'error':'already_consumed'}
        if now > float(d['expires_utc_epoch']): c.execute('ROLLBACK'); return {'ok':False,'error':'expired'}
        for k,expected in [('experiment_id',experiment_id),('operation',operation),('config_hash',config_hash),('source_commit',source_commit)]:
            if d[k]!=expected or record.get(k)!=expected:
                c.execute('ROLLBACK'); return {'ok':False,'error':f'binding_mismatch:{k}'}
        c.execute('UPDATE authorizations SET consumed_at_utc_epoch=?, consumed_by=? WHERE auth_id=? AND consumed_at_utc_epoch IS NULL',(now,consumer,d['auth_id']))
        if c.execute('SELECT changes()').fetchone()[0]!=1:
            c.execute('ROLLBACK'); return {'ok':False,'error':'consume_race_lost'}
        c.execute('COMMIT'); return {'ok':True,'auth_id':d['auth_id']}
    except Exception as e:
        try: c.execute('ROLLBACK')
        except Exception: pass
        return {'ok':False,'error':f'exception:{e}'}
    finally: c.close()

def _load_grant_ledger():
    import importlib.util as _iu
    from pathlib import Path as _P
    gp=_P(__file__).resolve().parents[2]/'stage_06/src/grant_ledger.py'
    spec=_iu.spec_from_file_location('_gl',str(gp)); mod=_iu.module_from_spec(spec); spec.loader.exec_module(mod)
    ledger_path=os.environ.get('CAIN42_TRUSTED_LEDGER_PATH','/var/lib/cain42/auth_ledger.db')
    return mod.GrantLedger(ledger_path)

def authorize_and_consume_grant(grant_id, *, operation, experiment_id, generation, target_state, now_utc=None, consumer='rsix'):
    try:
        gl=_load_grant_ledger()
    except Exception as e:
        return {'ok':False,'error':f'grant_ledger_unavailable:{e}'}
    return gl.consume(grant_id, operation=operation, target_state=target_state, experiment_id=experiment_id, generation=generation, now_utc=now_utc, consumer=consumer)

def guarded_write_json(path, obj, *, auth_record=None, operation, experiment_id, config_hash, source_commit, now_utc=None, generation=0):
    """Fail-closed: no mutation before successful auth consume."""
    target_state=str(path)
    grant_id=os.environ.get('RSIX_GRANT_ID')
    if grant_id:
        res=authorize_and_consume_grant(grant_id, operation=operation, experiment_id=experiment_id, generation=generation, target_state=target_state, now_utc=now_utc)
    else:
        if auth_record is None:
            return {'ok':False,'mutated':False,'error':'missing_auth_record'}
        res=authorize_and_consume(auth_record, operation=operation, experiment_id=experiment_id, config_hash=config_hash, source_commit=source_commit, target_state=target_state, now_utc=now_utc)
    if not res.get('ok'):
        return {'ok':False,'mutated':False,'error':res.get('error')}
    before = Path(path).read_bytes() if Path(path).exists() else b''
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    data=json.dumps(obj,indent=2,ensure_ascii=False)+"\n"
    # register manifest in grant mode
    grant_id=os.environ.get('RSIX_GRANT_ID')
    if grant_id:
        try:
            gl=_load_grant_ledger()
            gl.register_manifest(grant_id, operation=operation, target_state=target_state, generation=generation, artifacts=[{'path':target_state,'sha256':_sha(data.encode())}])
        except Exception as e:
            return {'ok':False,'mutated':False,'error':f'manifest_registration_failed:{e}'}
    tmp=Path(str(path)+'.tmp'); tmp.write_text(data); os.replace(str(tmp), str(path))
    if grant_id:
        try:
            gl.mark_artifact_committed(grant_id, operation=operation, artifact_path=target_state, generation=generation, sha256=_sha(data.encode()))
        except Exception:
            pass
    return {'ok':True,'mutated':True,'before_hash':_sha(before),'after_hash':_sha(data.encode())}
