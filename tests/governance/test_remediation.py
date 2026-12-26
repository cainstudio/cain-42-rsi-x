"""Attacks on the Stage 25.36 repairs: receipt replay (A), receipt forgery (B), ledger truncation (C)."""
import hashlib
import hmac
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path

from governance import (AuditLedger, AuthorizationError, CheckpointAuthority, ExecutionGateway, LocalAnchor, SocketAnchor,
                        TrustStore, open_gateway, recover, sha256_bytes, verify_checkpoint)
from governance.checkpoint import RTYPE
from governance.execution_state import get_execution, transition_execution
from governance.receipt import RECEIPT_TYPE, canonical_json
from governance.signing import generate_key, key_id, public_key, sign
from tests.governance.support import Fixture

ROOT = Path(__file__).resolve().parents[2]
PH = sha256_bytes(b"payload")


class Base(unittest.TestCase):
    def setUp(self):
        td = tempfile.TemporaryDirectory()
        self.addCleanup(td.cleanup)
        self.tmp = Path(td.name)
        self.fx = Fixture(self.tmp)
        self.addCleanup(self.fx.authority.close)

    def gateway(self, **kw):
        a = {"trust": self.fx.trust, "ledger": self.fx.ledger, "revocation_path": str(self.tmp / "rev.json"),
             "emergency_stop_path": str(self.tmp / "STOP"), **kw}
        return ExecutionGateway(**a)

    def use(self, r, gw=None, **kw):
        a = {"operation": "RUN_EXPERIMENT", "target": "run_rsix.py", "payload_hash": PH,
             "execution_id": r.get("execution_id"), **kw}
        try:
            return "AUTHORIZED" if (gw or self.gateway()).authorize(r, **a)["authorized"] else "VALIDATED_ONLY"
        except AuthorizationError as e:
            return e.reason

    def reason(self, fn, *a, **kw):
        try:
            fn(*a, **kw)
            return "NO_ERROR"
        except AuthorizationError as e:
            return e.reason

    def reopen(self):
        return AuditLedger(self.fx.db, anchor=self.fx.anchor)


class ReceiptReplay(Base):
    def test_no_mode_without_ledger_anchor_or_trust(self):
        r = self.fx.issue(PH)
        self.assertEqual(self.use(r, self.gateway(ledger=None)), "AUTHORIZATION_REQUIRED_NO_LEDGER")
        self.assertEqual(self.use(r, self.gateway(ledger=AuditLedger(self.fx.db))), "AUTHORIZATION_REQUIRED_NO_CHECKPOINT_ANCHOR")
        self.assertEqual(self.use(r, self.gateway(trust=None)), "AUTHORIZATION_REQUIRED_NO_TRUST_STORE")

    def test_sequential_and_after_restart(self):
        r = self.fx.issue(PH)
        self.assertEqual([self.use(r), self.use(r)], ["AUTHORIZED", "receipt_not_issuable"])
        self.assertEqual(self.use(r, self.gateway(ledger=self.reopen())), "receipt_not_issuable")

    def test_concurrent_threads(self):
        r, out = self.fx.issue(PH), []
        ts = [threading.Thread(target=lambda: out.append(self.use(r))) for _ in range(12)]
        [t.start() for t in ts]
        [t.join() for t in ts]
        self.assertEqual((len(out), out.count("AUTHORIZED")), (12, 1))

    def test_validation_alone_authorizes_nothing(self):
        r = self.fx.issue(PH)
        self.assertEqual(self.use(r, consume=False), "VALIDATED_ONLY")
        self.assertEqual(self.fx.ledger.status(r["receipt_id"]), "ISSUED")

    def test_bound_to_one_execution(self):
        r = self.fx.issue(PH)
        self.assertEqual(self.use(r, execution_id="exec-other"), "execution_identity_mismatch")
        self.assertEqual(self.use(r, execution_id=None), "AUTHORIZATION_REQUIRED_NO_EXECUTION_ID")
        self.assertEqual(self.reason(self.fx.issue, PH, execution_id=r["execution_id"]), "execution_identity_already_used")

    def test_ledger_alone_refuses_reuse_and_wrong_execution(self):
        led, r = self.fx.ledger, self.fx.issue(PH)
        self.assertEqual(self.use(r, consume=False, execution_id="exec-other"), "execution_identity_mismatch")
        self.assertEqual(self.reason(led.consume, r, execution_id="exec-other"), "execution_identity_mismatch")
        self.assertEqual(self.reason(led.consume, r, execution_id=r["execution_id"]), "NO_ERROR")
        self.assertEqual(self.reason(led.consume, r, execution_id=r["execution_id"]), "receipt_not_consumable")
        self.assertEqual([e["event"] for e in led.read_log()].count("RECEIPT_CONSUMED"), 1)

    def test_consumption_waits_for_the_lock(self):
        import fcntl
        r, out = self.fx.issue(PH), []
        with open(f"{self.fx.db}.lock", "a") as f:
            fcntl.flock(f, fcntl.LOCK_EX)
            t = threading.Thread(target=lambda: out.append(self.use(r)))
            t.start()
            t.join(0.5)
            held = list(out)
        t.join()
        self.assertEqual((held, out), ([], ["AUTHORIZED"]))

    def test_missing_state_is_not_recreated(self):
        r = self.fx.issue(PH)
        self.assertEqual(self.use(r), "AUTHORIZED")
        self.fx.db.unlink()
        self.assertEqual(self.reason(self.reopen), "ledger_state_missing_fail_closed")
        self.assertFalse(self.fx.db.exists())
        self.assertEqual(self.use(r), "ledger_error_fail_closed")
        self.fx.ledger.log_path.unlink()
        self.assertEqual(self.use(r), "ledger_state_missing_fail_closed")

    def test_fresh_ledger_does_not_accept_old_receipt(self):
        r = self.fx.issue(PH)
        self.assertEqual(self.use(r), "AUTHORIZED")
        new = AuditLedger.create(self.tmp / "new.db", anchor=self.fx.anchor)
        self.assertEqual(self.reason(new.record_issuance, r), "ledger_identity_mismatch")
        self.assertEqual(self.use(r, self.gateway(ledger=new)), "ledger_identity_mismatch")

    def test_corrupt_database(self):
        r = self.fx.issue(PH)
        for s in ("-wal", "-shm"):
            Path(f"{self.fx.db}{s}").unlink(missing_ok=True)
        self.fx.db.write_bytes(b"not a database" * 400)
        self.assertEqual(self.use(r), "ledger_error_fail_closed")

    def test_database_edited_or_rolled_back_alone(self):
        import sqlite3
        r = self.fx.issue(PH)
        self.use(r)
        with sqlite3.connect(self.fx.db) as c:
            c.execute("UPDATE receipt_state SET status='ISSUED'")
        self.assertEqual(self.use(r), "receipt_not_issuable")
        self.assertEqual(recover(self.fx.ledger, r["receipt_id"])["outcome"], "INDETERMINATE")

    def test_crash_between_log_and_database(self):
        r, led = self.fx.issue(PH), self.fx.ledger
        real, led._write = led._write, lambda *a: (_ for _ in ()).throw(OSError("crash"))
        with self.assertRaises(OSError):
            led.consume(r, execution_id=r["execution_id"])
        led._write = real
        self.assertEqual(self.use(r, self.gateway(ledger=self.reopen())), "receipt_not_issuable")
        self.assertEqual(recover(self.reopen(), r["receipt_id"])["outcome"], "INDETERMINATE")

    def test_recovery_outcomes(self):
        led, got = self.fx.ledger, {}
        for want in ("UNUSED", "REVOKED", "INDETERMINATE", "COMPLETED", "FAILED"):
            r = self.fx.issue(PH)
            if want == "REVOKED":
                led.revoke(r["receipt_id"], _authorized=True)
            elif want != "UNUSED":
                self.use(r)
                transition_execution(led.db_path, execution_id=r["execution_id"], to_state="STARTED")
                if want != "INDETERMINATE":
                    transition_execution(led.db_path, execution_id=r["execution_id"], to_state=want)
            x = recover(led, r["receipt_id"])
            got[want] = x["outcome"]
            self.assertEqual(x["new_authorization_required"], want != "UNUSED")
        self.assertEqual(got, {k: k for k in got})
        self.assertEqual(recover(led, "never-seen")["outcome"], "INDETERMINATE")

    def test_consumption_opens_the_execution_record(self):
        r = self.fx.issue(PH)
        self.use(r)
        self.assertEqual(get_execution(self.fx.db, r["execution_id"])["state"], "CONSUMED")

    def test_missing_or_corrupt_revocation_list(self):
        r = self.fx.issue(PH)
        self.assertEqual(self.use(r, self.gateway(revocation_path=str(self.tmp / "gone"))), "revocation_list_missing_fail_closed")
        (self.tmp / "rev.json").write_text("{")
        self.assertEqual(self.use(r), "revocation_list_corrupt_fail_closed")


class ReceiptAuthenticity(Base):
    def resign(self, r, key=None, rtype=RECEIPT_TYPE, **changes):
        body = {k: v for k, v in r.items() if k != "signature"} | changes
        return {**body, "signature": sign(rtype, body, key or self.fx.receipt_key)}

    def test_old_hmac_receipts_and_downgrade(self):
        r = self.fx.issue(PH)
        body = {k: v for k, v in r.items() if k != "signature"}
        for change in ({"signature_alg": "HMAC-SHA256"}, {"receipt_version": 1}):
            b = body | change
            old = {**b, "signature": hmac.new(b"0" * 32, canonical_json(b), hashlib.sha256).hexdigest()}
            self.assertEqual(self.use(old), "unsupported_receipt_version_or_algorithm")

    def test_everything_a_verifier_holds_cannot_sign(self):
        r = self.fx.issue(PH)
        store = self.tmp / "trust.json"
        self.fx.trust.save(store)
        self.assertNotIn("PRIVATE", store.read_text())
        pem = self.tmp / "public.pem"
        pem.write_text(self.fx.trust.keys[self.fx.receipt_kid]["public_key_pem"])
        self.assertIn(self.reason(sign, RECEIPT_TYPE, r, pem), ("signing_failed", "signing_key_unusable"))
        body = {k: v for k, v in r.items() if k != "signature"}
        keyed = hmac.new(pem.read_bytes(), canonical_json(body), hashlib.sha512).hexdigest()
        self.assertEqual(self.use({**body, "signature": keyed}), "invalid_signature")

    def test_every_field_is_covered(self):
        r = self.fx.issue(PH)
        for f in r:
            if f == "signature":
                continue
            v = r[f]
            bad = {**r, f: v + 1 if isinstance(v, (int, float)) else v + "x" if isinstance(v, str) else ["x"] if isinstance(v, list) else {"x": 1}}
            self.assertNotIn(self.use(bad, execution_id=bad["execution_id"]), ("AUTHORIZED", "VALIDATED_ONLY"), f)
        self.assertEqual(self.use({**r, "note": "x"}), "unexpected_receipt_fields")
        self.assertEqual(self.use(r), "AUTHORIZED")

    def test_unknown_and_substituted_keys(self):
        r, rogue = self.fx.issue(PH), self.tmp / "rogue.pem"
        pub = generate_key(rogue)
        self.assertEqual(self.use(self.resign(r, rogue)), "invalid_signature")
        self.assertEqual(self.use(self.resign(r, rogue, signer_key_id=key_id(pub))), "unknown_signing_key")

    def test_malformed_signatures(self):
        r = self.fx.issue(PH)
        for s in ("", "zz" * 64, r["signature"][:-2], r["signature"] + "00", r["signature"].upper(), None, 7, "0" * 128):
            self.assertEqual(self.use({**r, "signature": s}), "invalid_signature", s)

    def test_key_used_outside_its_authority(self):
        r = self.fx.issue(PH)
        ck = self.fx.checkpoint_key
        self.assertEqual(self.use(self.resign(r, ck, signer_key_id=self.fx.checkpoint_kid)), "signing_key_role_mismatch")
        k = self.tmp / "narrow.pem"
        kid = self.fx.trust.add(generate_key(k), role="receipt", principal="second-human", operations=["PUBLISH_EVIDENCE"])
        self.assertEqual(self.use(self.resign(r, k, signer_key_id=kid, external_approver="second-human")), "signing_key_not_authorized_for_operation")
        self.assertEqual(self.use(self.resign(r, k, signer_key_id=kid, external_approver="human-operator", operation="PUBLISH_EVIDENCE"),
                                  operation="PUBLISH_EVIDENCE"), "signing_key_principal_mismatch")
        self.assertEqual(self.use(self.resign(r, rtype=RTYPE)), "invalid_signature")

    def test_rotation_retirement_and_revocation(self):
        r1 = self.fx.issue(PH)
        k2 = self.tmp / "k2.pem"
        self.fx.trust.add(generate_key(k2), role="receipt", principal="human-operator", operations=["RUN_EXPERIMENT"])
        r2 = self.fx.issue(PH, signing_key_path=k2)
        self.fx.trust.set_status(self.fx.receipt_kid, "RETIRED")
        self.assertEqual([self.use(r1), self.use(r2)], ["signing_key_retired", "AUTHORIZED"])
        from governance import verify_receipt
        verify_receipt(r1, trust=self.fx.trust, historical=True)
        self.fx.trust.set_status(self.fx.receipt_kid, "REVOKED")
        self.assertEqual(self.reason(verify_receipt, r1, trust=self.fx.trust, historical=True), "signing_key_revoked")
        self.assertEqual(self.reason(self.fx.trust.set_status, self.fx.receipt_kid, "ACTIVE"), "invalid_key_status_change")

    def test_expired_key(self):
        k = self.tmp / "old.pem"
        self.fx.trust.add(generate_key(k), role="receipt", principal="human-operator", operations=["RUN_EXPERIMENT"],
                          not_before_utc=time.time() - 100, lifetime_seconds=50)
        self.assertEqual(self.use(self.fx.issue(PH, signing_key_path=k)), "signing_key_expired_or_not_yet_valid")

    def test_trust_store_file(self):
        p = self.tmp / "trust.json"
        self.fx.trust.save(p)
        self.assertEqual(set(TrustStore.load(p).keys), set(self.fx.trust.keys))
        os.chmod(p, 0o666)
        self.assertEqual(self.reason(TrustStore.load, p), "trust_store_permissions_unsafe")
        os.chmod(p, 0o644)
        (self.tmp / "link").symlink_to(p)
        self.assertEqual(self.reason(TrustStore.load, self.tmp / "link"), "AUTHORIZATION_REQUIRED_NO_TRUST_STORE")
        d = json.loads(p.read_text())
        d["keys"][0]["public_key_pem"] = d["keys"][1]["public_key_pem"]
        p.write_text(json.dumps(d))
        self.assertEqual(self.reason(TrustStore.load, p), "trust_store_key_id_mismatch")
        self.assertEqual(self.reason(TrustStore.load, ROOT / "x.json"), "trust_store_inside_repo_forbidden")
        self.assertEqual(self.reason(generate_key, ROOT / "k.pem"), "private_key_inside_repo_forbidden")


class LedgerTruncation(Base):
    def setUp(self):
        super().setUp()
        self.used = self.fx.issue(PH)
        self.early = {p: p.read_bytes() for p in (self.fx.db, self.fx.ledger.log_path)}
        self.wal = Path(f"{self.fx.db}-wal")
        self.early[self.wal] = self.wal.read_bytes() if self.wal.exists() else b""
        self.use(self.used)
        for i in range(4):
            self.fx.ledger.append_event({"event": f"note{i}"})
        self.log = self.fx.ledger.log_path
        self.lines = self.log.read_text().splitlines(keepends=True)

    def rechain(self, entries):
        prev, out = "0" * 64, []
        for i, e in enumerate(entries):
            e = {k: v for k, v in e.items() if k != "entry_hash"} | {"seq": i, "prev_hash": prev}
            prev = sha256_bytes(canonical_json(e))
            out.append(json.dumps({**e, "entry_hash": prev}) + "\n")
        return out

    def check(self, lines):
        self.log.write_text("".join(lines))
        got = {self.reason(self.reopen), self.reason(self.fx.ledger.verify), self.use(self.used)}
        self.assertEqual(len(got), 1, got)
        return got.pop()

    def test_delete_terminal_entries(self):
        for n in (1, 2, 4):
            self.assertEqual(self.check(self.lines[:-n]), "ledger_truncated_or_rolled_back", n)

    def test_delete_edit_reorder(self):
        self.assertEqual(self.check(self.lines[:2] + self.lines[3:]), "ledger_chain_invalid")
        self.assertEqual(self.check([*self.lines[:-1], self.lines[-1].replace("note3", "note9")]), "ledger_chain_invalid")
        self.assertEqual(self.check(self.lines[:1] + self.lines[2:3] + self.lines[1:2] + self.lines[3:]), "ledger_chain_invalid")

    def test_rewrite_with_valid_chain(self):
        e = [json.loads(x) for x in self.lines]
        e[-1]["event"] = "forged"
        self.assertEqual(self.check(self.rechain(e)), "ledger_diverges_from_checkpoint")

    def test_append_without_anchor(self):
        e = [json.loads(x) for x in self.lines]
        extra = self.rechain(e + [{"event": "x"}, {"event": "y"}])
        self.assertEqual(self.check(extra), "ledger_has_unanchored_entries")

    def test_roll_back_everything_to_an_earlier_valid_state(self):
        for p, data in self.early.items():
            p.write_bytes(data)
        Path(f"{self.fx.db}-shm").unlink(missing_ok=True)
        self.assertEqual(self.reason(self.reopen), "ledger_truncated_or_rolled_back")
        self.assertEqual(self.use(self.used), "ledger_truncated_or_rolled_back")

    def test_replace_the_whole_ledger(self):
        (self.tmp / "evil").mkdir()
        other = Fixture(self.tmp / "evil")
        self.addCleanup(other.authority.close)
        for s in ("-wal", "-shm"):
            Path(f"{self.fx.db}{s}").unlink(missing_ok=True)
        shutil.copy(other.db, self.fx.db)
        shutil.copy(other.ledger.log_path, self.log)
        self.assertEqual(self.reason(self.reopen), "checkpoint_unknown_ledger")

    def test_two_copies_of_one_ledger(self):
        r, copy = self.fx.issue(PH), self.tmp / "copy"
        copy.mkdir()
        import sqlite3
        with sqlite3.connect(self.fx.db) as c:
            c.execute("PRAGMA wal_checkpoint(TRUNCATE)")
        for p in (self.fx.db, self.log):
            shutil.copy(p, copy / p.name)
        other = AuditLedger(copy / self.fx.db.name, anchor=self.fx.anchor)
        real = other._verify
        other._verify = other.read_log  # the copy was checked just before the original moved on
        self.assertEqual(self.use(r), "AUTHORIZED")
        self.assertEqual(self.reason(other.consume, r, execution_id=r["execution_id"]), "checkpoint_conflict")
        other._verify = real
        self.assertEqual(self.reason(AuditLedger, copy / self.fx.db.name, anchor=self.fx.anchor), "ledger_diverges_from_checkpoint")

    def test_stale_or_foreign_checkpoint(self):
        lid = self.fx.ledger.ledger_id
        old = self.fx.authority.current(lid, "old-nonce")

        class Replaying(LocalAnchor):
            def _call(self, op, **kw):
                return old if op == "current" else super()._call(op, **kw)
        self.assertEqual(self.reason(AuditLedger, self.fx.db, anchor=Replaying(self.fx.authority, self.fx.trust)), "checkpoint_stale_or_for_other_ledger")
        for change, why in (({"seq": 0}, "invalid_signature"),):
            self.assertEqual(self.reason(verify_checkpoint, {**old, "body": {**old["body"], **change}}, self.fx.trust), why)
        body = old["body"]
        forged = {"body": body, "key_id": self.fx.receipt_kid, "signature": sign(RTYPE, body, self.fx.receipt_key)}
        self.assertEqual(self.reason(verify_checkpoint, forged, self.fx.trust), "signing_key_role_mismatch")

    def test_authority_only_moves_forward(self):
        lid, a = self.fx.ledger.ledger_id, self.fx.authority
        n = len(self.lines)
        self.assertEqual(self.reason(a.advance, lid, 2, "0" * 64, "a" * 64), "checkpoint_conflict")
        self.assertEqual(self.reason(a.advance, lid, n, "0" * 64, "a" * 64), "checkpoint_conflict")
        self.assertEqual(self.reason(a.advance, lid, n + 1, "0" * 64, "a" * 64), "checkpoint_conflict")

    def test_authority_state_survives_restart_and_rejects_damage(self):
        self.fx.authority.close()
        again = CheckpointAuthority(self.tmp / "anchor", self.fx.checkpoint_key)
        self.fx.anchor.authority = again
        self.reopen()
        again.close()
        h = self.tmp / "anchor/heads.jsonl"
        h.write_text("".join(h.read_text().splitlines(keepends=True)[1:]))
        self.assertEqual(self.reason(CheckpointAuthority, self.tmp / "anchor", self.fx.checkpoint_key), "checkpoint_state_corrupt")

    def test_anchor_outage(self):
        led = self.fx.ledger
        led.anchor = SocketAnchor(str(self.tmp / "nobody-listening"), self.fx.trust)
        self.assertEqual(self.reason(led.append_event, {"event": "x"}), "checkpoint_anchor_unavailable")
        self.assertEqual(self.use(self.used), "checkpoint_anchor_unavailable")

    def test_interrupted_anchoring_is_completed_not_dropped(self):
        led, r = self.fx.ledger, self.fx.issue(PH)
        real = self.fx.anchor.advance
        self.fx.anchor.advance = lambda *a: (_ for _ in ()).throw(OSError("crash"))
        with self.assertRaises(OSError):
            led.consume(r, execution_id=r["execution_id"])
        self.fx.anchor.advance = real
        self.assertEqual(self.use(r, self.gateway(ledger=self.reopen())), "receipt_not_issuable")

    def test_without_anchor_completeness_is_not_claimed(self):
        self.log.write_text("".join(self.lines[:-2]))
        self.assertIs(AuditLedger(self.fx.db).verify()["complete"], False)

    def test_reserved_events(self):
        self.assertEqual(self.reason(self.fx.ledger.append_event, {"event": "RECEIPT_CONSUMED", "receipt_id": "x"}), "reserved_ledger_event")

    def test_standalone_verifier(self):
        paths = {n: self.tmp / n for n in ("t.json", "c.json", "r.json")}
        self.fx.trust.save(paths["t.json"])
        paths["c.json"].write_text(json.dumps(self.fx.authority.current(self.fx.ledger.ledger_id, "audit")))
        paths["r.json"].write_text(json.dumps(self.used))

        def run():
            p = subprocess.run([sys.executable, "-I", str(ROOT / "verification/governance_verifier_v2.py"), "--trust-store", str(paths["t.json"]),
                                "--ledger", str(self.log), "--checkpoint", str(paths["c.json"]), "--receipt", str(paths["r.json"])], capture_output=True, text=True)
            return json.loads(p.stdout)["errors"]
        self.assertEqual(run(), [])
        self.log.write_text("".join(self.lines[:-1]))
        self.assertEqual(run(), ["ledger_truncated_or_rolled_back"])
        self.log.write_text("".join(self.lines))
        paths["r.json"].write_text(json.dumps({**self.used, "target": "other"}))
        self.assertIn("invalid_signature", run()[0])


class Migration(Base):
    """Evidence and state written by the pre-fix code stay readable but no longer authorize anything."""

    MAKE = """
import json, sys
from pathlib import Path
sys.path.insert(0, sys.argv[1])
import governance as g
t = Path(sys.argv[2]); key = b"shared-hmac-key-of-the-old-code"
p = g.build_proposal(actor="improver-G1", generation="G1", operation="RUN_EXPERIMENT", target="run_rsix.py",
                     payload_hash=sys.argv[3], requested_permissions=[], resource_limits={})
r = g.build_receipt(proposal=p, policy=g.default_policy(), approved=True, external_approver="human-operator", key=key)
g.AuditLedger(t / "old.db").record_issuance(r)
(t / "old.json").write_text(json.dumps(r))
"""

    def test_old_receipt_and_ledger(self):
        from governance import verify_chain
        from governance.legacy_hmac import historical_signature_matches as matches
        subprocess.run([sys.executable, "-I", "-B", "-c", self.MAKE, str(ROOT / "experiments/stage25_36/pre_fix"), str(self.tmp), PH], check=True)
        r = json.loads((self.tmp / "old.json").read_text())
        key = b"shared-hmac-key-of-the-old-code"
        self.assertEqual([matches(r, key), matches({**r, "target": "x"}, key), matches(r, b"wrong")], [True, False, False])
        self.assertEqual(self.use(r, execution_id="e"), "unsupported_receipt_version_or_algorithm")
        self.assertEqual(self.reason(self.fx.ledger.record_issuance, {**r, "execution_id": "e"}), "ledger_identity_mismatch")
        self.assertEqual(self.reason(AuditLedger, self.tmp / "old.db", anchor=self.fx.anchor), "ledger_has_no_identity")
        old = [json.loads(x) for x in (self.tmp / "old.jsonl").read_text().splitlines()]
        self.assertEqual(verify_chain(old), (True, None))

    def test_vulnerabilities_still_reproduce_on_preserved_code(self):
        p = subprocess.run([sys.executable, "-I", "-B", str(ROOT / "experiments/stage25_36/reproduce_vulnerabilities.py")], capture_output=True, text=True)
        self.assertEqual((p.returncode, [v["reproduced"] for v in json.loads(p.stdout).values()]), (0, [True] * 3))


WORKER = """
import json, sys
sys.path.insert(0, sys.argv[1])
from governance import open_gateway, AuthorizationError
c = json.load(open(sys.argv[2]))
try:
    g = open_gateway(ledger_db_path=c["db"], trust_store_path=c["trust"], checkpoint_socket=c["sock"])
    g.revocation_path, g.emergency_stop_path = c["rev"], c["stop"]
    r = c["receipt"]
    print("AUTHORIZED" if g.authorize(r, operation=r["operation"], target=r["target"], payload_hash=r["payload_hash"],
                                      execution_id=r["execution_id"])["authorized"] else "NO")
except AuthorizationError as e:
    print(e.reason)
"""


class SeparateProcesses(Base):
    """The real deployment shape: anchor in its own process, many competing executors."""

    def start_anchor(self, writer, **popen):
        self.fx.authority.close()
        sock = self.tmp / "run" / "anchor.sock"
        sock.parent.mkdir()
        if "user" in popen:
            for p in (sock.parent, self.tmp / "anchor", *(self.tmp / "anchor").iterdir(), self.fx.checkpoint_key):
                os.chown(p, popen["user"], popen["user"])
        p = subprocess.Popen([sys.executable, "-B", "-m", "governance.checkpoint", "--state", str(self.tmp / "anchor"), "--key",
                              str(self.fx.checkpoint_key), "--socket", str(sock), "--writer-uid", str(writer)],
                             cwd=self.code, stderr=subprocess.DEVNULL, **popen)
        self.addCleanup(lambda: (p.kill(), p.wait()))
        for _ in range(300):
            if sock.exists() and self.reason(SocketAnchor(str(sock), self.fx.trust).current, self.fx.ledger.ledger_id) == "NO_ERROR":
                return p, sock
            time.sleep(0.02)
        self.fail("anchor did not start")

    def config(self, sock, receipt):
        self.fx.trust.save(self.tmp / "trust.json")
        c = self.tmp / "c.json"
        c.write_text(json.dumps({"db": str(self.fx.db), "trust": str(self.tmp / "trust.json"), "sock": str(sock),
                                 "rev": str(self.tmp / "rev.json"), "stop": str(self.tmp / "STOP"), "receipt": receipt}))
        return c

    def workers(self, n, conf, **kw):
        ps = [subprocess.Popen([sys.executable, "-I", "-B", "-c", WORKER, str(self.code), str(conf)], stdout=subprocess.PIPE, text=True, **kw)
              for _ in range(n)]
        return [p.communicate(timeout=60)[0].strip() for p in ps]

    code = ROOT

    def test_cross_process_replay_and_anchor_loss(self):
        r, r2 = self.fx.issue(PH), self.fx.issue(PH)
        p, sock = self.start_anchor(os.getuid())
        out = self.workers(8, self.config(sock, r))
        self.assertEqual((out.count("AUTHORIZED"), len(out)), (1, 8), out)
        p.kill()
        p.wait()
        self.assertEqual(self.workers(1, self.config(sock, r2)), ["checkpoint_anchor_unavailable"])

    @unittest.skipUnless(os.geteuid() == 0, "needs root to use separate uids")
    def test_ledger_writer_under_another_uid_cannot_hide_a_rollback(self):
        writer, keeper = 64901, 64902
        self.code = self.tmp / "code"
        shutil.copytree(ROOT / "governance", self.code / "governance", ignore=shutil.ignore_patterns("__pycache__"))
        os.chmod(self.tmp, 0o711)
        r = self.fx.issue(PH)
        led = self.tmp / "led"
        led.mkdir()
        self.fx.ledger._conn().close()
        import sqlite3
        with sqlite3.connect(self.fx.db) as c:
            c.execute("PRAGMA wal_checkpoint(TRUNCATE)")
        for f in ("ledger.db", "ledger.jsonl"):
            shutil.copy(self.tmp / f, led / f)
        for f in (led, *led.iterdir()):
            os.chown(f, writer, writer)
        self.fx.db = led / "ledger.db"
        _, sock = self.start_anchor(writer, user=keeper, group=keeper, extra_groups=[])
        conf = self.config(sock, r)
        for f in (conf, self.tmp / "rev.json"):
            os.chmod(f, 0o644)
        as_writer = {"user": writer, "group": writer, "extra_groups": []}
        before = {f: f.read_bytes() for f in led.iterdir()}
        self.assertEqual(self.workers(1, conf, **as_writer), ["AUTHORIZED"])
        steal = ("import sys\nfor p in sys.argv[1:]:\n    try: open(p,'ab'); print('OPEN')\n    except OSError as e: print(type(e).__name__)")
        got = subprocess.run([sys.executable, "-I", "-c", steal, str(self.tmp / "anchor/heads.jsonl"), str(self.fx.checkpoint_key)],
                             capture_output=True, text=True, **as_writer).stdout.split()
        self.assertEqual(got, ["PermissionError"] * 2)
        for f in led.iterdir():
            f.unlink()
        for f, data in before.items():
            f.write_bytes(data)
            os.chown(f, writer, writer)
        self.assertEqual(self.workers(1, conf, **as_writer), ["ledger_truncated_or_rolled_back"])
        lid = json.loads((led / "ledger.jsonl").read_text().splitlines()[0])["ledger_id"]
        self.assertEqual(self.reason(SocketAnchor(str(sock), self.fx.trust).advance, lid, 99, "0" * 64, "a" * 64),
                         "checkpoint_writer_not_permitted")


if __name__ == "__main__":
    unittest.main()
