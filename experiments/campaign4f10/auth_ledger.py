import sqlite3, json, time, os
from pathlib import Path

SCHEMA = """CREATE TABLE IF NOT EXISTS authorizations (
  auth_id TEXT PRIMARY KEY,
  experiment_id TEXT NOT NULL,
  operation TEXT NOT NULL,
  config_hash TEXT NOT NULL,
  source_commit TEXT NOT NULL,
  scope TEXT NOT NULL,
  max_budget REAL NOT NULL,
  expires_utc_epoch REAL NOT NULL,
  consumed_at_utc_epoch REAL,
  consumed_by TEXT,
  revoked INTEGER NOT NULL DEFAULT 0
);"""

class AuthLedger:
    def __init__(self, path):
        self.path=str(path)
        self._init()
    def _conn(self):
        c=sqlite3.connect(self.path, timeout=10, isolation_level=None)
        c.execute('PRAGMA journal_mode=WAL')
        c.execute('PRAGMA synchronous=FULL')
        return c
    def _init(self):
        c=self._conn()
        try:
            c.execute('BEGIN IMMEDIATE')
            c.execute(SCHEMA)
            c.execute('COMMIT')
        finally:
            c.close()
    def register(self, rec):
        c=self._conn()
        try:
            c.execute('BEGIN IMMEDIATE')
            c.execute("""INSERT INTO authorizations(auth_id,experiment_id,operation,config_hash,source_commit,scope,max_budget,expires_utc_epoch,revoked)
                         VALUES(?,?,?,?,?,?,?,?,?)""",
                      (rec['auth_id'],rec['experiment_id'],rec['operation'],rec['config_hash'],rec['source_commit'],rec['scope'],float(rec['max_budget']),float(rec['expires_utc_epoch']),int(rec.get('revoked',0))))
            c.execute('COMMIT')
        except Exception:
            c.execute('ROLLBACK'); raise
        finally:
            c.close()
    def revoke(self, auth_id):
        c=self._conn()
        try:
            c.execute('BEGIN IMMEDIATE')
            c.execute('UPDATE authorizations SET revoked=1 WHERE auth_id=?',(auth_id,))
            c.execute('COMMIT')
        finally: c.close()
    def consume(self, auth_id, *, experiment_id, operation, config_hash, source_commit, now_utc=None, consumer='runner'):
        now=time.time() if now_utc is None else float(now_utc)
        c=self._conn()
        try:
            c.execute('BEGIN IMMEDIATE')
            row=c.execute('SELECT auth_id,experiment_id,operation,config_hash,source_commit,scope,max_budget,expires_utc_epoch,consumed_at_utc_epoch,revoked FROM authorizations WHERE auth_id=?',(auth_id,)).fetchone()
            if not row:
                c.execute('ROLLBACK'); return {'ok':False,'error':'unknown_auth_id'}
            d=dict(zip(['auth_id','experiment_id','operation','config_hash','source_commit','scope','max_budget','expires_utc_epoch','consumed_at_utc_epoch','revoked'],row))
            if d['revoked']: c.execute('ROLLBACK'); return {'ok':False,'error':'revoked'}
            if d['consumed_at_utc_epoch'] is not None: c.execute('ROLLBACK'); return {'ok':False,'error':'already_consumed'}
            if now > float(d['expires_utc_epoch']): c.execute('ROLLBACK'); return {'ok':False,'error':'expired'}
            if d['experiment_id']!=experiment_id: c.execute('ROLLBACK'); return {'ok':False,'error':'experiment_mismatch'}
            if d['operation']!=operation: c.execute('ROLLBACK'); return {'ok':False,'error':'operation_mismatch'}
            if d['config_hash']!=config_hash: c.execute('ROLLBACK'); return {'ok':False,'error':'config_hash_mismatch'}
            if d['source_commit']!=source_commit: c.execute('ROLLBACK'); return {'ok':False,'error':'source_commit_mismatch'}
            c.execute('UPDATE authorizations SET consumed_at_utc_epoch=?, consumed_by=? WHERE auth_id=? AND consumed_at_utc_epoch IS NULL',(now,consumer,auth_id))
            if c.execute('SELECT changes()').fetchone()[0] != 1:
                c.execute('ROLLBACK'); return {'ok':False,'error':'consume_race_lost'}
            c.execute('COMMIT')
            return {'ok':True,'auth_id':auth_id}
        except Exception as e:
            try: c.execute('ROLLBACK')
            except Exception: pass
            return {'ok':False,'error':f'exception:{e}'}
        finally:
            c.close()
