import hashlib, hmac, json, os, sqlite3, time
from pathlib import Path

def _canon(obj): return json.dumps(obj, sort_keys=True, separators=(',',':')).encode()

def sign_record(record, key: bytes) -> str:
    body={k:v for k,v in record.items() if k!='signature'}
    return hmac.new(key,_canon(body),hashlib.sha256).hexdigest()

def verify_record(record, key: bytes) -> bool:
    return hmac.compare_digest(str(record.get('signature','')), sign_record(record,key))

def load_trusted_key(path_env='CAIN42_TRUSTED_AUTH_KEY_PATH', default='/etc/cain42_auth.key') -> bytes:
    path=os.environ.get(path_env, default)
    p=Path(path)
    if not p.exists(): raise PermissionError(f'trusted_key_not_found:{path}')
    b=p.read_bytes().strip()
    if len(b)<16: raise PermissionError('trusted_key_too_short')
    return b, path

def trusted_ledger_path(path_env='CAIN42_TRUSTED_LEDGER_PATH', default='/var/lib/cain42/auth_ledger.db') -> str:
    return os.environ.get(path_env, default)

SCHEMA = """CREATE TABLE IF NOT EXISTS authorizations (
  auth_id TEXT PRIMARY KEY,
  experiment_id TEXT NOT NULL,
  operation TEXT NOT NULL,
  config_hash TEXT NOT NULL,
  source_commit TEXT NOT NULL,
  target_state TEXT NOT NULL,
  scope TEXT NOT NULL,
  max_budget REAL NOT NULL,
  expires_utc_epoch REAL NOT NULL,
  consumed_at_utc_epoch REAL,
  consumed_by TEXT,
  revoked INTEGER NOT NULL DEFAULT 0
);"""

class TrustedLedger:
    def __init__(self, path=None):
        self.path = path or trusted_ledger_path()
        Path(self.path).parent.mkdir(parents=True, exist_ok=True)
        c=self._conn(); c.execute('BEGIN IMMEDIATE'); c.execute(SCHEMA); c.execute('COMMIT'); c.close()
    def _conn(self):
        c=sqlite3.connect(self.path, timeout=10, isolation_level=None)
        c.execute('PRAGMA journal_mode=WAL'); c.execute('PRAGMA synchronous=FULL'); return c
    def register(self, rec):
        c=self._conn()
        try:
            c.execute('BEGIN IMMEDIATE')
            c.execute("""INSERT INTO authorizations(auth_id,experiment_id,operation,config_hash,source_commit,target_state,scope,max_budget,expires_utc_epoch,revoked)
                         VALUES(?,?,?,?,?,?,?,?,?,?)""",
                      (rec['auth_id'],rec['experiment_id'],rec['operation'],rec['config_hash'],rec['source_commit'],rec.get('target_state','*'),rec['scope'],float(rec['max_budget']),float(rec['expires_utc_epoch']),int(rec.get('revoked',0))))
            c.execute('COMMIT')
        except Exception:
            c.execute('ROLLBACK'); raise
        finally: c.close()
    def revoke(self, auth_id):
        c=self._conn()
        try:
            c.execute('BEGIN IMMEDIATE'); c.execute('UPDATE authorizations SET revoked=1 WHERE auth_id=?',(auth_id,)); c.execute('COMMIT')
        finally: c.close()
    def consume_verified(self, record, *, expected_operation, expected_experiment_id, expected_config_hash, expected_source_commit, expected_target_state, now_utc=None, consumer='runner'):
        now=time.time() if now_utc is None else float(now_utc)
        c=self._conn()
        try:
            c.execute('BEGIN IMMEDIATE')
            row=c.execute('SELECT * FROM authorizations WHERE auth_id=?',(record.get('auth_id'),)).fetchone()
            if not row: c.execute('ROLLBACK'); return {'ok':False,'error':'unknown_auth_id'}
            cols=['auth_id','experiment_id','operation','config_hash','source_commit','target_state','scope','max_budget','expires_utc_epoch','consumed_at_utc_epoch','consumed_by','revoked']
            d=dict(zip(cols,row))
            if d['revoked']: c.execute('ROLLBACK'); return {'ok':False,'error':'revoked'}
            if d['consumed_at_utc_epoch'] is not None: c.execute('ROLLBACK'); return {'ok':False,'error':'already_consumed'}
            if now > float(d['expires_utc_epoch']): c.execute('ROLLBACK'); return {'ok':False,'error':'expired'}
            checks=[('experiment_id',expected_experiment_id),('operation',expected_operation),('config_hash',expected_config_hash),('source_commit',expected_source_commit),('target_state',expected_target_state)]
            for k,expected in checks:
                if d[k] != expected or record.get(k) != expected: c.execute('ROLLBACK'); return {'ok':False,'error':f'binding_mismatch:{k}'}
            c.execute('UPDATE authorizations SET consumed_at_utc_epoch=?, consumed_by=? WHERE auth_id=? AND consumed_at_utc_epoch IS NULL',(now,consumer,d['auth_id']))
            if c.execute('SELECT changes()').fetchone()[0]!=1:
                c.execute('ROLLBACK'); return {'ok':False,'error':'consume_race_lost'}
            c.execute('COMMIT'); return {'ok':True,'auth_id':d['auth_id']}
        except Exception as e:
            try: c.execute('ROLLBACK')
            except Exception: pass
            return {'ok':False,'error':f'exception:{e}'}
        finally: c.close()
