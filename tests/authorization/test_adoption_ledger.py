import sqlite3

import pytest

from improver.governance.authorization import AdoptionLedger


def test_hash_only_adoption_writer_is_retired_and_legacy_rows_are_not_authoritative(tmp_path, monkeypatch):
    monkeypatch.setenv("RSIX_AUTHORITY", "local-development")
    path = tmp_path / "legacy.db"
    with sqlite3.connect(path) as conn:
        conn.execute("CREATE TABLE adoptions (adoption_id TEXT PRIMARY KEY, status TEXT)")
        conn.execute("INSERT INTO adoptions VALUES ('legacy', 'ADOPTION_COMMITTED')")
    ledger = AdoptionLedger(path)
    with pytest.raises(TypeError, match="receipt_hash"):
        ledger.commit_adoption(receipt_hash="f" * 64, adoption_id="legacy")
    assert ledger.committed_adoption("legacy", 1) is None
    with sqlite3.connect(path) as conn:
        assert conn.execute("SELECT * FROM adoptions").fetchall() == [("legacy", "ADOPTION_COMMITTED")]
