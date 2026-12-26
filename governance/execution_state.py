"""Durable execution lifecycle records (minimal).

States are persisted in the same SQLite DB as receipt state.
This does NOT claim exactly-once external side effects.
"""
from __future__ import annotations
import json, os, sqlite3, time
from pathlib import Path
from typing import Any, Dict, Optional
from .receipt import AuthorizationError, canonical_json, sha256_bytes

STATES = {
    "CREATED","AUTHORIZED","CONSUMED","STARTED","RUNNING","COMPLETED",
    "FAILED","INTERRUPTED","PARTIALLY_COMMITTED","RECOVERY_REQUIRED","RECOVERED","REJECTED"
}
TERMINAL = {"COMPLETED","FAILED","RECOVERED","REJECTED"}
ALLOWED = {
    "CREATED": {"AUTHORIZED","REJECTED"},
    "AUTHORIZED": {"CONSUMED","REJECTED"},
    "CONSUMED": {"STARTED","INTERRUPTED","RECOVERY_REQUIRED","FAILED"},
    "STARTED": {"RUNNING","COMPLETED","FAILED","INTERRUPTED","PARTIALLY_COMMITTED","RECOVERY_REQUIRED"},
    "RUNNING": {"COMPLETED","FAILED","INTERRUPTED","PARTIALLY_COMMITTED","RECOVERY_REQUIRED"},
    "INTERRUPTED": {"RECOVERY_REQUIRED","RECOVERED","FAILED"},
    "PARTIALLY_COMMITTED": {"RECOVERY_REQUIRED","RECOVERED","FAILED"},
    "RECOVERY_REQUIRED": {"RECOVERED","FAILED"},
}

def _conn(db_path: Path) -> sqlite3.Connection:
    conn = sqlite3.connect(str(db_path), timeout=10.0, isolation_level=None)
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.execute("PRAGMA synchronous=FULL;")
    conn.execute("PRAGMA busy_timeout=5000;")
    return conn

def ensure_table(db_path: str | Path) -> None:
    db=Path(db_path); db.parent.mkdir(parents=True, exist_ok=True)
    conn=_conn(db)
    try:
        conn.execute("""
        CREATE TABLE IF NOT EXISTS execution_state (
            execution_id TEXT PRIMARY KEY,
            receipt_id TEXT NOT NULL,
            operation TEXT NOT NULL,
            target TEXT NOT NULL,
            payload_hash TEXT NOT NULL,
            actor TEXT NOT NULL,
            generation_identity TEXT NOT NULL,
            state TEXT NOT NULL,
            created_at_utc REAL NOT NULL,
            updated_at_utc REAL NOT NULL,
            process_id INTEGER,
            exit_code INTEGER,
            evidence_hash TEXT,
            error TEXT
        )""")
        conn.execute("""
        CREATE TABLE IF NOT EXISTS execution_transitions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            execution_id TEXT NOT NULL,
            from_state TEXT,
            to_state TEXT NOT NULL,
            ts_utc REAL NOT NULL,
            process_id INTEGER,
            detail TEXT
        )""")
    finally:
        conn.close()

def _get_state(conn, execution_id: str) -> Optional[str]:
    row=conn.execute("SELECT state FROM execution_state WHERE execution_id=?", (execution_id,)).fetchone()
    return None if row is None else str(row[0])

def insert_execution(*, execution_id: str, receipt_id: str, operation: str, target: str, payload_hash: str,
                     actor: str, generation_identity: str, state: str, now: float) -> list:
    """SQL for a new execution, so receipt consumption can include it in its own transaction."""
    return [("""INSERT INTO execution_state (execution_id,receipt_id,operation,target,payload_hash,actor,generation_identity,state,created_at_utc,updated_at_utc,process_id)
                VALUES (?,?,?,?,?,?,?,?,?,?,?)""",
             (execution_id,receipt_id,operation,target,payload_hash,actor,generation_identity,state,now,now,os.getpid())),
            ("""INSERT INTO execution_transitions (execution_id,from_state,to_state,ts_utc,process_id,detail)
                VALUES (?,?,?,?,?,?)""",(execution_id,None,state,now,os.getpid(),None))]

def create_execution(db_path: str|Path, *, execution_id: str, receipt_id: str, operation: str, target: str,
                     payload_hash: str, actor: str, generation_identity: str, state: str='CONSUMED') -> Dict[str,Any]:
    ensure_table(db_path)
    if state not in STATES: raise AuthorizationError('invalid_execution_state', {'state':state})
    conn=_conn(Path(db_path))
    try:
        conn.execute("BEGIN IMMEDIATE;")
        if _get_state(conn, execution_id) is not None:
            conn.execute("ROLLBACK;")
            raise AuthorizationError('execution_already_exists', {'execution_id':execution_id})
        now=time.time()
        for sql, args in insert_execution(execution_id=execution_id, receipt_id=receipt_id, operation=operation, target=target,
                                          payload_hash=payload_hash, actor=actor, generation_identity=generation_identity,
                                          state=state, now=now):
            conn.execute(sql, args)
        conn.execute("COMMIT;")
    except AuthorizationError:
        raise
    except Exception as exc:
        try: conn.execute("ROLLBACK;")
        except Exception: pass
        raise AuthorizationError('execution_state_error_fail_closed', {'error_type':type(exc).__name__})
    finally:
        conn.close()
    return {'execution_id':execution_id,'state':state}

def transition_execution(db_path: str|Path, *, execution_id: str, to_state: str, detail: Optional[str]=None,
                         exit_code: Optional[int]=None, evidence_hash: Optional[str]=None) -> Dict[str,Any]:
    ensure_table(db_path)
    if to_state not in STATES: raise AuthorizationError('invalid_execution_state', {'state':to_state})
    conn=_conn(Path(db_path))
    try:
        conn.execute("BEGIN IMMEDIATE;")
        cur=_get_state(conn, execution_id)
        if cur is None:
            conn.execute("ROLLBACK;")
            raise AuthorizationError('execution_not_found', {'execution_id':execution_id})
        allowed=ALLOWED.get(cur,set())
        if to_state not in allowed:
            conn.execute("ROLLBACK;")
            raise AuthorizationError('invalid_execution_transition', {'from':cur,'to':to_state})
        now=time.time()
        conn.execute("""UPDATE execution_state SET state=?, updated_at_utc=?, process_id=?, exit_code=COALESCE(?,exit_code), evidence_hash=COALESCE(?,evidence_hash), error=COALESCE(?,error)
                        WHERE execution_id=? AND state=?""",
                     (to_state, now, os.getpid(), exit_code, evidence_hash, detail, execution_id, cur))
        changed=conn.execute("SELECT changes()").fetchone()[0]
        if changed!=1:
            conn.execute("ROLLBACK;")
            raise AuthorizationError('execution_transition_race_fail_closed', {'execution_id':execution_id})
        conn.execute("""INSERT INTO execution_transitions (execution_id,from_state,to_state,ts_utc,process_id,detail)
                        VALUES (?,?,?,?,?,?)""",(execution_id,cur,to_state,now,os.getpid(),detail))
        conn.execute("COMMIT;")
    except AuthorizationError:
        raise
    except Exception as exc:
        try: conn.execute("ROLLBACK;")
        except Exception: pass
        raise AuthorizationError('execution_state_error_fail_closed', {'error_type':type(exc).__name__})
    finally:
        conn.close()
    return {'execution_id':execution_id,'from':cur,'to':to_state}

def get_execution(db_path: str|Path, execution_id: str) -> Optional[Dict[str,Any]]:
    ensure_table(db_path)
    conn=_conn(Path(db_path))
    try:
        row=conn.execute("SELECT execution_id,receipt_id,operation,target,payload_hash,actor,generation_identity,state,created_at_utc,updated_at_utc,process_id,exit_code,evidence_hash,error FROM execution_state WHERE execution_id=?", (execution_id,)).fetchone()
        if row is None: return None
        keys=['execution_id','receipt_id','operation','target','payload_hash','actor','generation_identity','state','created_at_utc','updated_at_utc','process_id','exit_code','evidence_hash','error']
        return dict(zip(keys,row))
    finally:
        conn.close()

def classify_recovery(db_path: str|Path, execution_id: str, *, expected_output_hash: Optional[str]=None) -> Dict[str,Any]:
    ex=get_execution(db_path, execution_id)
    if ex is None:
        return {'classification':'UNKNOWN','reason':'execution_not_found'}
    st=ex['state']
    if st=='COMPLETED':
        if expected_output_hash and ex.get('evidence_hash') != expected_output_hash:
            return {'classification':'UNRECOVERABLE','reason':'completed_but_evidence_hash_mismatch','execution':ex}
        return {'classification':'ALREADY_COMMITTED','reason':'terminal_completed','execution':ex}
    if st in ('FAILED','REJECTED','RECOVERED'):
        return {'classification':'SAFE_TO_RECONCILE','reason':f'terminal_{st.lower()}_needs_new_authorization','execution':ex}
    if st in ('CONSUMED','STARTED','RUNNING','INTERRUPTED','PARTIALLY_COMMITTED','RECOVERY_REQUIRED'):
        return {'classification':'UNKNOWN','reason':f'nonterminal_state_{st.lower()}_requires_manual_inspection','execution':ex}
    return {'classification':'UNKNOWN','reason':'unrecognized_state','execution':ex}

