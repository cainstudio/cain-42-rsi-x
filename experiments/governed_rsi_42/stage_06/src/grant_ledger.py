import hashlib, hmac, json, os, sqlite3, time
from pathlib import Path

def _canon(obj): return json.dumps(obj, sort_keys=True, separators=(',',':')).encode()
def _sha(b:bytes): return hashlib.sha256(b).hexdigest()

def sign(record, key:bytes):
    body={k:v for k,v in record.items() if k!='signature'}
    record['signature']=hmac.new(key,_canon(body),hashlib.sha256).hexdigest(); return record
def verify(record, key:bytes):
    body={k:v for k,v in record.items() if k!='signature'}
    return hmac.compare_digest(str(record.get('signature','')), hmac.new(key,_canon(body),hashlib.sha256).hexdigest())

SCHEMA = """CREATE TABLE IF NOT EXISTS grants (
 grant_id TEXT PRIMARY KEY, campaign_id TEXT, scope TEXT, max_operations INTEGER, max_generations INTEGER,
 expires_utc_epoch REAL, revoked INTEGER DEFAULT 0, consumed_operations INTEGER DEFAULT 0
);
CREATE TABLE IF NOT EXISTS grant_consumptions (
 id INTEGER PRIMARY KEY AUTOINCREMENT, grant_id TEXT, operation TEXT, target_state TEXT, experiment_id TEXT,
 generation INTEGER, consumed_at_utc_epoch REAL, consumer TEXT, UNIQUE(grant_id, operation, target_state, generation)
);
CREATE TABLE IF NOT EXISTS artifact_manifest (
 id INTEGER PRIMARY KEY AUTOINCREMENT, grant_id TEXT, operation TEXT, target_state TEXT, artifact_path TEXT, artifact_sha256 TEXT, generation INTEGER, status TEXT, UNIQUE(grant_id, operation, artifact_path, generation)
);"""

class GrantLedger:
    def __init__(self, path):
        self.path=str(path); Path(self.path).parent.mkdir(parents=True, exist_ok=True)
        c=self._conn(); c.executescript(SCHEMA); c.commit(); c.close()
    def _conn(self):
        c=sqlite3.connect(self.path, timeout=10, isolation_level=None)
        c.execute('PRAGMA journal_mode=WAL'); c.execute('PRAGMA synchronous=FULL'); return c

    def register_manifest(self, grant_id, *, operation, target_state, generation, artifacts):
        """artifacts: list of {path, sha256}"""
        c=self._conn()
        try:
            c.execute('BEGIN IMMEDIATE')
            for a in artifacts:
                c.execute('INSERT OR REPLACE INTO artifact_manifest(grant_id,operation,target_state,artifact_path,artifact_sha256,generation,status) VALUES(?,?,?,?,?,?,?)',
                          (grant_id,operation,target_state,a['path'],a.get('sha256'),int(generation),'EXPECTED'))
            c.execute('COMMIT')
        except Exception:
            c.execute('ROLLBACK'); raise
        finally: c.close()

    def mark_artifact_committed(self, grant_id, *, operation, artifact_path, generation, sha256):
        c=self._conn()
        try:
            c.execute('BEGIN IMMEDIATE')
            c.execute('UPDATE artifact_manifest SET status=?, artifact_sha256=? WHERE grant_id=? AND operation=? AND artifact_path=? AND generation=?',
                      ('COMMITTED', sha256, grant_id, operation, artifact_path, int(generation)))
            c.execute('COMMIT')
        except Exception:
            c.execute('ROLLBACK'); raise
        finally: c.close()

    def list_manifest(self, grant_id=None):
        c=self._conn()
        if grant_id:
            rows=c.execute('SELECT grant_id,operation,target_state,artifact_path,artifact_sha256,generation,status FROM artifact_manifest WHERE grant_id=? ORDER BY id',(grant_id,)).fetchall()
        else:
            rows=c.execute('SELECT grant_id,operation,target_state,artifact_path,artifact_sha256,generation,status FROM artifact_manifest ORDER BY id').fetchall()
        c.close()
        cols=['grant_id','operation','target_state','artifact_path','artifact_sha256','generation','status']
        return [dict(zip(cols,r)) for r in rows]

    def register_grant(self, grant):
        c=self._conn()
        try:
            c.execute('BEGIN IMMEDIATE')
            c.execute('INSERT INTO grants(grant_id,campaign_id,scope,max_operations,max_generations,expires_utc_epoch,revoked) VALUES(?,?,?,?,?,?,?)',
                      (grant['grant_id'],grant['campaign_id'],grant['scope'],int(grant['max_operations']),int(grant['max_generations']),float(grant['expires_utc_epoch']),int(grant.get('revoked',0))))
            c.execute('COMMIT')
        except Exception:
            c.execute('ROLLBACK'); raise
        finally: c.close()
    def revoke(self, grant_id):
        c=self._conn(); c.execute('BEGIN IMMEDIATE'); c.execute('UPDATE grants SET revoked=1 WHERE grant_id=?',(grant_id,)); c.execute('COMMIT'); c.close()
    def consume(self, grant_id, *, operation, target_state, experiment_id, generation, now_utc=None, consumer='rsix'):
        now=time.time() if now_utc is None else float(now_utc)
        c=self._conn()
        try:
            c.execute('BEGIN IMMEDIATE')
            row=c.execute('SELECT grant_id,campaign_id,scope,max_operations,max_generations,expires_utc_epoch,revoked,consumed_operations FROM grants WHERE grant_id=?',(grant_id,)).fetchone()
            if not row: c.execute('ROLLBACK'); return {'ok':False,'error':'unknown_grant'}
            d=dict(zip(['grant_id','campaign_id','scope','max_operations','max_generations','expires_utc_epoch','revoked','consumed_operations'],row))
            if d['revoked']: c.execute('ROLLBACK'); return {'ok':False,'error':'revoked'}
            if now > float(d['expires_utc_epoch']): c.execute('ROLLBACK'); return {'ok':False,'error':'expired'}
            if int(generation) > int(d['max_generations']): c.execute('ROLLBACK'); return {'ok':False,'error':'generation_limit_exceeded'}
            if int(d['consumed_operations']) >= int(d['max_operations']): c.execute('ROLLBACK'); return {'ok':False,'error':'operation_budget_exhausted'}
            # idempotency: same op/target/gen can be seen as already recorded
            existing=c.execute('SELECT id FROM grant_consumptions WHERE grant_id=? AND operation=? AND target_state=? AND generation=?',(grant_id,operation,target_state,int(generation))).fetchone()
            if existing:
                c.execute('ROLLBACK'); return {'ok':False,'error':'already_consumed_for_target'}
            c.execute('INSERT INTO grant_consumptions(grant_id,operation,target_state,experiment_id,generation,consumed_at_utc_epoch,consumer) VALUES(?,?,?,?,?,?,?)',
                      (grant_id,operation,target_state,experiment_id,int(generation),now,consumer))
            c.execute('UPDATE grants SET consumed_operations=consumed_operations+1 WHERE grant_id=?',(grant_id,))
            c.execute('COMMIT')
            return {'ok':True,'grant_id':grant_id,'consumed_operations':int(d['consumed_operations'])+1}
        except Exception as e:
            try: c.execute('ROLLBACK')
            except Exception: pass
            return {'ok':False,'error':f'exception:{e}'}
        finally: c.close()
