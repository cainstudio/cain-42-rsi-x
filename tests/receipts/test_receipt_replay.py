import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from improver.evaluation_engine.security_profile import make_receipt, sha256_obj
from improver.governance.authorization import ReceiptLedger, ReceiptReplayError


def _r():
    return make_receipt(
        candidate={"id": "c1", "kind": "param", "strategy": "epsilon_greedy"},
        task_spec={"n_tasks": 1, "seeds": [1], "task_uids_sha256": sha256_obj(["t"])},
        generation=1, parent_generation=0,
        evaluator_commit="deadbeef", worker_commit="deadbeef",
        policy={"id": "p1"},
        required_profile="VALIDATION_ONLY", actual_profile="VALIDATION_ONLY",
        controls={}, execution={"n_evals": 1, "n_failures": 0}, result={"mean_quality": 0.1, "rows": [{"uid": "t", "domain": "MATH", "quality": 0.1}]},
    )


def test_receipt_first_record_ok(tmp_path):
    ledger = ReceiptLedger(tmp_path/"r.db")
    r = _r()
    out = ledger.record(r)
    assert out["status"] == "VERIFIED"
    assert ledger.check(r["receipt_hash"]) is not None


def test_receipt_duplicate_rejected(tmp_path):
    ledger = ReceiptLedger(tmp_path/"r.db")
    r = _r()
    ledger.record(r)
    with pytest.raises(ReceiptReplayError):
        ledger.record(r)


def test_receipt_persists_across_restart(tmp_path):
    db = tmp_path/"r.db"
    r = _r()
    ReceiptLedger(db).record(r)
    ledger2 = ReceiptLedger(db)
    assert ledger2.check(r["receipt_hash"]) is not None
    with pytest.raises(ReceiptReplayError):
        ledger2.record(r)
