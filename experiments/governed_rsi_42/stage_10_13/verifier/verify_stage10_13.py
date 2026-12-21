#!/usr/bin/env python3
"""Stage 10.13 standalone verifier.

Independent of the code under test: imports nothing from the repository (run it
with `python3 -I`), re-implements every check from the on-disk formats, and trusts
only (a) the authority's public key and (b) the harness record — observations the
supervising process made from outside the governed child (pids, exit codes, ledger
chain head and file hashes captured at the barrier and after the kill).

Usage:
  python3 -I verify_stage10_13.py --run-dir RUN --harness-record RUN/harness_record.json [--json-out F]
Exit 0 = PASS (every check passed), 1 = FAIL, 2 = verifier could not run.
Requires the `cryptography` package (Ed25519 verification).
"""
import argparse
import hashlib
import json
import sqlite3
import sys
from pathlib import Path

GENESIS = "0" * 64
SCHEMA = "cain42.stage10_13.v1"
SLOTS = [("prereg", "write_preregistration", -1, "experiments/preregistrations"),
         ("G0", "commit_generation", 0, "generations/G0"), ("G1", "commit_generation", 1, "generations/G1"),
         ("G2", "commit_generation", 2, "generations/G2"), ("G3", "commit_generation", 3, "generations/G3"),
         ("G4", "commit_generation", 4, "generations/G4"), ("G5", "commit_generation", 5, "generations/G5"),
         ("analysis", "write_analysis_batch", -2, ".")]


def canon(o):
    return json.dumps(o, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()


def h(b):
    return hashlib.sha256(b).hexdigest()


def ed_ok(pub, rec):
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
    from cryptography.exceptions import InvalidSignature
    body = {k: v for k, v in rec.items() if k != "signature"}
    try:
        Ed25519PublicKey.from_public_bytes(pub).verify(bytes.fromhex(str(rec.get("signature", ""))), canon(body))
        return True
    except (InvalidSignature, ValueError, TypeError):
        return False


class V:
    def __init__(self):
        self.checks = []

    def check(self, cid, name, ok, **detail):
        self.checks.append({"id": cid, "name": name, "pass": bool(ok), **({"detail": detail} if detail else {})})
        return ok


def verify(run_dir: Path, hr: dict):
    v = V()
    pub = bytes.fromhex((run_dir / "authority/authority_ed25519.pub.hex").read_text().strip())
    db = run_dir / "ledger/ledger.db"
    out = run_dir / "out"
    try:
        c = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
        ic = c.execute("PRAGMA integrity_check").fetchone()[0]
    except sqlite3.DatabaseError as e:
        v.check("V01", "ledger_integrity", False, error=str(e))
        return v
    v.check("V01", "ledger_integrity", ic == "ok", integrity_check=ic)
    q = lambda sql, *a: c.execute(sql, a).fetchall()  # noqa: E731

    # V02 event chain
    prev, n, chain_ok, events = GENESIS, 0, True, []
    for seq, ts, ex, kind, body, ph, hh in q("SELECT seq,ts,execution_id,kind,body,prev_hash,hash FROM g13_events ORDER BY seq"):
        n += 1
        if seq != n or ph != prev or h(canon([seq, ts, ex, kind, body, ph])) != hh:
            chain_ok = False
        prev = hh
        events.append({"seq": seq, "ex": ex, "kind": kind, "body": json.loads(body), "hash": hh})
    anchored = hr.get("final_chain_head")
    v.check("V02", "event_chain_intact_and_anchored", chain_ok and n > 0 and anchored is not None and prev == anchored,
            events=n, chain_head=prev, harness_anchor=anchored)

    # V03 grant
    grow = q("SELECT v FROM g13_meta WHERE k='grant'")
    grant = json.loads(grow[0][0]) if grow else {}
    file_grant = json.loads((run_dir / "tokens/grant.json").read_text())
    g = q("SELECT grant_id,campaign_id,scope,max_operations,max_generations,expires_utc_epoch,revoked,consumed_operations FROM grants")
    grant_ok = bool(grant) and ed_ok(pub, grant) and canon(grant) == canon(file_grant) and len(g) == 1 and \
        tuple(g[0][:6]) == (grant.get("grant_id"), grant.get("campaign_id"), grant.get("scope"), grant.get("max_operations"),
                            grant.get("max_generations"), grant.get("expires_utc_epoch")) and g[0][6] == 0
    gev = [e for e in events if e["kind"] == "GRANT_REGISTERED"]
    grant_ok = grant_ok and len(gev) == 1 and gev[0]["seq"] == 1 and gev[0]["body"].get("grant_sha256") == h(canon(grant))
    v.check("V03", "grant_signed_and_unmodified", grant_ok)
    grant_sha = h(canon(grant))
    gid = grant.get("grant_id")

    # V04 token signatures + bindings
    ops = q("SELECT op_key,slot,auth_id,operation,generation,target_rel,state,manifest_sha256,consumption_id,token_json,"
            "intent_execution,commit_execution,recovery_attempts FROM g13_ops")
    cols = ["op_key", "slot", "auth_id", "operation", "generation", "target_rel", "state", "manifest_sha256", "consumption_id",
            "token_json", "intent_execution", "commit_execution", "recovery_attempts"]
    ops = [dict(zip(cols, r)) for r in ops]
    bad_tok = []
    for o in ops:
        t = json.loads(o["token_json"])
        exp = {"schema": SCHEMA, "kind": "operation_authorization", "slot": o["slot"], "operation": o["operation"],
               "generation": o["generation"], "target_rel": o["target_rel"], "grant_id": gid, "grant_sha256": grant_sha,
               "auth_id": o["auth_id"], "outdir": hr.get("outdir"), "source_commit": hr.get("source_commit"),
               "experiment_id": hr.get("experiment_id")}
        mism = [k for k, val in exp.items() if t.get(k) != val]
        if not ed_ok(pub, t) or mism:
            bad_tok.append({"slot": o["slot"], "sig_ok": ed_ok(pub, t), "mismatch": mism})
        disk_tok = run_dir / "tokens" / f"{o['slot']}.json"
        if not disk_tok.exists() or canon(json.loads(disk_tok.read_text())) != canon(t):
            bad_tok.append({"slot": o["slot"], "issued_token_differs": True})
    v.check("V04", "authorizations_signed_and_bound", not bad_tok, bad=bad_tok)

    # V05 distinct authorization per registered slot
    slots = sorted(o["slot"] for o in ops)
    auths = [o["auth_id"] for o in ops]
    by_slot = {o["slot"]: o for o in ops}
    reg_ok = all(s in by_slot and (by_slot[s]["operation"], by_slot[s]["generation"], by_slot[s]["target_rel"]) == (op, gen, tr)
                 for s, op, gen, tr in SLOTS)
    v.check("V05", "distinct_authorization_per_operation",
            len(set(auths)) == len(auths) == len(SLOTS) and slots == sorted(s for s, *_ in SLOTS) and reg_ok and
            by_slot.get("G1", {}).get("auth_id") != by_slot.get("G0", {}).get("auth_id"),
            n_ops=len(ops), distinct_auth_ids=len(set(auths)))

    # V06 budget accounting (no recharge, no double consumption)
    cons = q("SELECT id,grant_id,operation,target_state,generation,consumer FROM grant_consumptions ORDER BY id")
    consumed = g[0][7] if g else None
    ev_consume = [e for e in events if e["kind"] == "AUTH_CONSUMED"]
    cons_ids = {r[0] for r in cons}
    map_ok = all(o["consumption_id"] in cons_ids for o in ops) and len({o["consumption_id"] for o in ops}) == len(ops)
    ev_ok = sorted(e["body"]["auth_id"] for e in ev_consume) == sorted(auths) and \
        all(e["ex"] == by_slot[e["body"]["slot"]]["intent_execution"] or by_slot[e["body"]["slot"]]["recovery_attempts"] > 0
            for e in ev_consume if e["body"].get("slot") in by_slot)
    v.check("V06", "budget_accounting",
            consumed == len(cons) == len(ops) == len(ev_consume) == len(SLOTS) and consumed <= grant.get("max_operations", -1)
            and map_ok and ev_ok and all(r[1] == gid for r in cons),
            consumed_operations=consumed, consumption_rows=len(cons), journal_ops=len(ops), consume_events=len(ev_consume),
            max_operations=grant.get("max_operations"))

    # V07 commit integrity
    arts = q("SELECT op_key,rel_path,sha256,size FROM g13_artifacts ORDER BY op_key,rel_path")
    bad_files, bad_manifest = [], []
    for o in ops:
        rows = sorted((r[1], r[2], r[3]) for r in arts if r[0] == o["op_key"])
        if h(canon([list(x) for x in rows])) != o["manifest_sha256"]:
            bad_manifest.append(o["slot"])
        for rel, sh, size in rows:
            p = out / rel
            if not p.is_file() or h(p.read_bytes()) != sh or p.stat().st_size != size:
                bad_files.append(rel)
    v.check("V07", "commit_integrity", all(o["state"] == "COMMITTED" for o in ops) and not bad_files and not bad_manifest,
            uncommitted=[o["slot"] for o in ops if o["state"] != "COMMITTED"], bad_files=bad_files[:20], bad_manifest=bad_manifest)

    # V08 no unaccounted artifacts
    accounted = {r[1] for r in arts}
    on_disk = {str(p.relative_to(out)) for p in out.rglob("*") if p.is_file()} if out.exists() else set()
    v.check("V08", "no_unaccounted_artifacts", on_disk == accounted,
            unaccounted=sorted(on_disk - accounted)[:20], missing=sorted(accounted - on_disk)[:20], n_files=len(on_disk))

    # V09 process identity + recovery lineage vs. harness observations
    exs = q("SELECT execution_id,pid,proc_starttime,boot_id,parent_execution_id,status FROM g13_executions ORDER BY started_at")
    procs = hr.get("processes", [])
    lin_ok = len(exs) == len(procs) and len(exs) >= 1
    lin_detail = []
    for i, (ex, pid, st, boot, parent, status) in enumerate(exs):
        pr = procs[i] if i < len(procs) else {}
        last = i == len(exs) - 1
        ok = pid == pr.get("pid") and st == pr.get("proc_starttime") and \
            parent == (exs[i - 1][0] if i else None) and status == ("COMPLETED" if last else "CRASHED") and \
            (pr.get("rc") == 0 if last else pr.get("rc") == -9)
        lin_ok = lin_ok and ok
        lin_detail.append({"execution": ex, "pid": pid, "observed_pid": pr.get("pid"), "status": status, "rc": pr.get("rc"), "ok": ok})
    for ex, pid, st, boot, parent, status in exs:
        if status == "CRASHED":
            det = [e for e in events if e["kind"] == "CRASH_DETECTED" and e["body"].get("crashed_execution") == ex
                   and e["body"].get("pid") == pid and e["body"].get("proc_starttime") == st]
            nxt = [i for i, e in enumerate(events) if e["kind"] == "EXEC_START" and e["body"].get("parent_execution_id") == ex]
            if len(det) != 1 or len(nxt) != 1 or events[nxt[0] - 1] is not det[0]:
                lin_ok = False
                lin_detail.append({"execution": ex, "crash_detection_event": False})
    idents = {(e[1], e[2]) for e in exs}
    v.check("V09", "process_identity_and_recovery_lineage", lin_ok and len(idents) == len(exs) and len({e[3] for e in exs}) == 1,
            executions=lin_detail)
    ex_ids = [e[0] for e in exs]

    # V10 crash boundary anchored by the harness
    crash = hr.get("crash")
    if crash:
        e1 = ex_ids[0] if ex_ids else None
        e1_kinds = [e["kind"] + ":" + str(e["body"].get("slot", e["body"].get("barrier", ""))) for e in events if e["ex"] == e1]
        expected = ["EXEC_START:", "AUTH_CONSUMED:prereg", "COMMITTED:prereg", "AUTH_CONSUMED:G0", "COMMITTED:G0",
                    "BARRIER_REACHED:post_G0_pre_G1"]
        bar = [e for e in events if e["kind"] == "BARRIER_REACHED"]
        anchor_ok = len(bar) == 1 and bar[0]["hash"] == crash.get("chain_head_at_barrier") == crash.get("chain_head_after_kill") \
            and crash.get("barrier_message", {}).get("chain_head") == bar[0]["hash"]
        v.check("V10", "crash_at_registered_boundary", e1_kinds == expected and anchor_ok and
                crash.get("barrier_message", {}).get("execution_id") == e1 and crash.get("p1_rc") == -9,
                first_execution_events=e1_kinds, anchor_ok=anchor_ok)
    # V11 recovery semantics
    if crash and len(ex_ids) == 2:
        e1, e2 = ex_ids
        pre = all(by_slot[s]["intent_execution"] == e1 and by_slot[s]["commit_execution"] == e1 for s in ("prereg", "G0"))
        post = all(by_slot[s]["intent_execution"] == e2 and by_slot[s]["commit_execution"] == e2 for s in by_slot if s not in ("prereg", "G0"))
        rec = {e["body"].get("slot") for e in events if e["ex"] == e2 and e["kind"] == "RECOVERED_COMMITTED"}
        e2_consumed = [e["body"]["slot"] for e in ev_consume if e["ex"] == e2]
        g0_same = all(crash.get("g0_hashes_at_barrier", {}).get(k) == h((out / k).read_bytes())
                      for k in crash.get("g0_hashes_at_barrier", {})) and len(crash.get("g0_hashes_at_barrier", {})) > 0
        no_retry = all(o["recovery_attempts"] == 0 for o in ops)
        v.check("V11", "recovery_without_duplication_or_recharge",
                pre and post and {"prereg", "G0"} <= rec and sorted(e2_consumed) == sorted(s for s in by_slot if s not in ("prereg", "G0"))
                and g0_same and no_retry and crash.get("consumptions_at_barrier") == 2,
                pre_crash_by_e1=pre, post_crash_by_e2=post, recovered_slots=sorted(x for x in rec if x),
                consumed_by_e2=e2_consumed, g0_bytes_identical=g0_same)
    elif crash:
        v.check("V11", "recovery_without_duplication_or_recharge", False, reason="expected exactly 2 executions")
    # V12 expected recovery of an interrupted op (fault-restart mode)
    if hr.get("expect_resumed_slot"):
        s = hr["expect_resumed_slot"]
        o = by_slot.get(s, {})
        resumed = [e for e in events if e["kind"] == "RECOVERY_RESUME" and e["body"].get("slot") == s]
        v.check("V12", "interrupted_operation_resumed_once", o.get("recovery_attempts") == 1 and len(resumed) == 1 and
                len(ex_ids) == 2 and o.get("commit_execution") == ex_ids[-1], recovery_attempts=o.get("recovery_attempts"))
    return v


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run-dir", required=True)
    ap.add_argument("--harness-record", required=True)
    ap.add_argument("--json-out")
    a = ap.parse_args()
    try:
        run_dir = Path(a.run_dir).resolve()
        hr = json.loads(Path(a.harness_record).read_text())
        v = verify(run_dir, hr)
    except Exception as e:  # cannot verify -> never PASS
        print(json.dumps({"verdict": "ERROR", "error": repr(e)}))
        return 2
    verdict = "PASS" if v.checks and all(x["pass"] for x in v.checks) else "FAIL"
    res = {"verdict": verdict, "run_dir": str(run_dir), "checks": v.checks,
           "failed": [x["id"] + ":" + x["name"] for x in v.checks if not x["pass"]]}
    if a.json_out:
        Path(a.json_out).write_text(json.dumps(res, indent=2, sort_keys=True) + "\n")
    print(json.dumps({"verdict": verdict, "failed": res["failed"], "n_checks": len(v.checks)}))
    return 0 if verdict == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
