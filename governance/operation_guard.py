"""Operation-level authorization guard (canonical API helper).

Use inside protected functions to enforce NO AUTHORIZATION -> NO EXECUTION at the operation boundary.
This complements (does not replace) runner-level guards.
"""
from __future__ import annotations
import os
from pathlib import Path
from typing import Any, Dict, Optional
from .gateway import open_gateway
from .receipt import AuthorizationError, check_emergency_stop

def require_operation_authorization(*, operation: str, target: str, payload_path: str, actor: Optional[str]=None,
                                     generation: Optional[str]=None, receipt_path: str='', ledger_db_path: str='', execution_id: str='', trust_store_path: str='', checkpoint_socket: str='', consume: bool=True) -> Dict[str, Any]:
    check_emergency_stop()
    rp = receipt_path or os.environ.get('CAIN42_RECEIPT_PATH','').strip()
    lp = ledger_db_path or os.environ.get('CAIN42_LEDGER_DB_PATH','').strip()
    if not rp:
        raise AuthorizationError('AUTHORIZATION_REQUIRED_NO_RECEIPT', {'operation':operation,'target':target})
    if not lp:
        raise AuthorizationError('AUTHORIZATION_REQUIRED_NO_LEDGER', {'operation':operation,'target':target})
    if not payload_path or not Path(payload_path).is_file():
        raise AuthorizationError('AUTHORIZATION_REQUIRED_NO_PAYLOAD_BINDING', {'operation':operation,'target':target})
    gw = open_gateway(ledger_db_path=lp, trust_store_path=trust_store_path, checkpoint_socket=checkpoint_socket)
    xid = execution_id or os.environ.get('CAIN42_EXECUTION_ID','').strip() or None
    return gw.authorize_file(rp, operation=operation, target=target, payload_path=payload_path, actor=actor, generation=generation, execution_id=xid, consume=consume)
