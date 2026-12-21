#!/usr/bin/env python3
"""CAIN-42 Stage 10.14 standalone offline verifier.

  python3 -I verify14.py RUN_DIR --trusted-keys TRUSTED_KEYS.json [--json OUT.json] [--sums SHA256SUMS.txt]

TRUSTED_KEYS.json maps run_id -> {"authority": fpr, "supervisor": fpr} (fpr = first 16
hex chars of SHA-256 of the raw Ed25519 public key). It is published separately from the
run directories (in the report and the git commit); without it the keys inside RUN_DIR
are self-asserted and V01 FAILS.

Imports NOTHING from the CAIN-42 runtime (no governor/broker/authority/harness code):
stdlib + `cryptography` (Ed25519 signature verification only). Reads an exported run
directory (no private keys needed or expected) and re-derives every claim from raw
evidence: SQLite ledger, anchors, signed grant/tokens/seal, output tree, quarantine
tree and the supervisor's harness record. Exit 0 = all checks pass, 1 = any check
fails, 2 = unusable input.

Checks
  V01 seal          supervisor signature + seal hashes equal the files present
  V02 ledger        integrity_check, event hash chain, anchors monotonic and consistent,
                    final head == harness record == last anchor (rollback detection)
  V03 grant         signed grant valid; ledger grant row == signed fields; issued copy equal
  V04 authorization every consumed token signature-valid and bound to this run/slot
  V05 budget        consumed == consumptions == journal ops + quarantined == AUTH_CONSUMED
                    events <= max_operations == harness-record expectation
  V06 replay        no auth_id consumed twice; one live op per slot; extra consumptions for
                    a slot only via reauthorization naming a quarantined auth_id
  V07 manifest      committed artifacts present, hashes/sizes equal, manifest digests
                    equal; output tree has no unaccounted files
  V08 quarantine    quarantined files present + hashes equal + absent from output tree
  V09 lineage       executions == harness record (pid/starttime/uid), distinct fresh UIDs,
                    broker mode, parent chain, CRASH_DETECTED placement, generation lineage
  V10 recovery      no slot consumed after it was committed; RECOVERED/COMPLETED_FROM_DISK/
                    RESUMED dispositions only where a predecessor crashed; recovery attempts
                    bounded; every operation has a disposition
  V11 fail-closed   outcome/exit codes/error match the harness record; a fail-closed run
                    leaves no uncommitted files in the output tree
  V12 publication   if RUN_DIR/../SHA256SUMS.txt or --sums is given, every listed file
                    hash matches
"""
import hashlib
import json
import sqlite3
import sys
from pathlib import Path

SCHEMA = "cain42.stage10_14.v1"
GENESIS = "0" * 64
SLOTS = {"prereg": ("write_preregistration", -1, "experiments/preregistrations"),
         **{f"G{i}": ("commit_generation", i, f"generations/G{i}") for i in range(6)},
         "analysis": ("write_analysis_batch", -2, ".")}
UID_MIN, UID_MAX = 64100, 64999


def canon(o):
    return json.dumps(o, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()


def h(b):
    return hashlib.sha256(b).hexdigest()


def hfile(p):
    return h(Path(p).read_bytes())


def tree(root):
    root = Path(root)
    return {str(p.relative_to(root)): hfile(p) for p in sorted(root.rglob("*")) if p.is_file()} if root.exists() else {}


def sig_ok(pub_hex, rec):
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
    from cryptography.exceptions import InvalidSignature
    try:
        body = {k: v for k, v in rec.items() if k != "signature"}
        Ed25519PublicKey.from_public_bytes(bytes.fromhex(pub_hex)).verify(bytes.fromhex(rec["signature"]), canon(body))
        return True
    except (InvalidSignature, ValueError, KeyError, TypeError):
        return False


def ev_hash(seq, ts, ex, kind, body, prev):
    return h(canon([seq, ts, ex, kind, body, prev]))


class V:
    def __init__(self):
        self.results = {}

    def check(self, cid, ok, msg=""):
        r = self.results.setdefault(cid, {"pass": True, "failures": []})
        if not ok:
            r["pass"] = False
            if len(r["failures"]) < 20:
                r["failures"].append(msg)
        return ok


def main(argv):
    if len(argv) < 2:
        print(__doc__)
        return 2
    run = Path(argv[1]).resolve()
    out_json = argv[argv.index("--json") + 1] if "--json" in argv else None
    sums = Path(argv[argv.index("--sums") + 1]) if "--sums" in argv else None
    tk_path = Path(argv[argv.index("--trusted-keys") + 1]) if "--trusted-keys" in argv else None
    v = V()
    try:
        hr = json.loads((run / "harness_record.json").read_text())
        seal = json.loads((run / "seal.json").read_text())
        apub = (run / "public/authority_ed25519.pub.hex").read_text().strip()
        spub = (run / "public/supervisor_ed25519.pub.hex").read_text().strip()
        ledger = run / "ledger/ledger.db"
        if not ledger.is_file():
            raise FileNotFoundError("ledger/ledger.db")
    except (OSError, ValueError) as e:
        print(json.dumps({"verdict": "UNUSABLE_INPUT", "error": repr(e)}))
        return 2
    exp = hr.get("expected", {})
    outdir = run / "out"
    qdir = run / "quarantine"

    # V01 seal ------------------------------------------------------------
    fpr = lambda hx: h(bytes.fromhex(hx))[:16]  # noqa: E731
    if tk_path is None:
        v.check("V01", False, "no --trusted-keys given: public keys in the run directory are self-asserted")
    else:
        tk = json.loads(tk_path.read_text()).get(hr.get("run_id"), {})
        v.check("V01", tk.get("authority") == fpr(apub), "authority public key not the trusted key for this run")
        v.check("V01", tk.get("supervisor") == fpr(spub), "supervisor public key not the trusted key for this run")
    v.check("V01", seal.get("schema") == SCHEMA and seal.get("kind") == "evidence_seal", "seal schema/kind")
    v.check("V01", sig_ok(spub, seal), "seal signature invalid")
    v.check("V01", seal.get("ledger_sha256") == hfile(ledger), "ledger hash != seal")
    v.check("V01", seal.get("anchors_sha256") == hfile(run / "anchors/anchors.jsonl"), "anchors hash != seal")
    v.check("V01", seal.get("harness_record_sha256") == hfile(run / "harness_record.json"), "harness record hash != seal")
    v.check("V01", seal.get("out_manifest_root") == h(canon(sorted(tree(outdir).items()))), "output tree != seal")
    v.check("V01", seal.get("quarantine_manifest_root") == h(canon(sorted(tree(qdir).items()))), "quarantine tree != seal")
    v.check("V01", seal.get("run_id") == hr.get("run_id"), "seal run_id != harness record")

    # V02 ledger ------------------------------------------------------------
    try:
        c = sqlite3.connect(f"file:{ledger}?mode=ro&immutable=1", uri=True)
        ic = c.execute("PRAGMA integrity_check").fetchone()[0]
        q = lambda sql, *a: c.execute(sql, a).fetchall()  # noqa: E731
        events = q("SELECT seq,ts,execution_id,kind,body,prev_hash,hash FROM g14_events ORDER BY seq")
    except sqlite3.DatabaseError as e:
        v.check("V02", False, f"ledger unreadable: {e}")
        return finish(v, hr, out_json)
    v.check("V02", ic == "ok", f"integrity_check={ic}")
    prev, hashes = GENESIS, []
    for i, (seq, ts, ex, kind, body, ph, hh) in enumerate(events, 1):
        if not v.check("V02", seq == i and ph == prev and ev_hash(seq, ts, ex, kind, body, ph) == hh, f"event chain broken at seq {seq}"):
            break
        prev = hh
        hashes.append(hh)
    anchors = [json.loads(l) for l in (run / "anchors/anchors.jsonl").read_text().splitlines() if l.strip()]
    v.check("V02", len(anchors) >= 1, "no anchors")
    last_n = 0
    for a in anchors:
        v.check("V02", a["n_events"] >= last_n, f"anchor regression {last_n}->{a['n_events']} (ledger rollback)")
        v.check("V02", a["n_events"] <= len(hashes) and a["n_events"] >= 1 and hashes[a["n_events"] - 1] == a["chain_head"],
                f"anchor at n={a['n_events']} not a prefix of the ledger chain (rollback/replacement)")
        last_n = max(last_n, a["n_events"])
    if anchors:
        v.check("V02", anchors[-1]["n_events"] == len(hashes), "last anchor does not cover the whole ledger")
    v.check("V02", hr.get("final_chain_head") == (hashes[-1] if hashes else None), "harness final_chain_head != ledger head")

    # V03 grant ------------------------------------------------------------
    gm = q("SELECT v FROM g14_meta WHERE k='grant'")
    grant = json.loads(gm[0][0]) if gm else {}
    v.check("V03", bool(gm), "no signed grant in ledger")
    v.check("V03", sig_ok(apub, grant), "grant signature invalid")
    try:
        v.check("V03", canon(json.loads((run / "tokens/grant.json").read_text())) == canon(grant), "issued grant != ledger grant")
    except OSError:
        v.check("V03", False, "tokens/grant.json missing")
    grows = q("SELECT grant_id,campaign_id,scope,max_operations,max_generations,expires_utc_epoch,revoked,consumed_operations FROM grants")
    v.check("V03", len(grows) == 1, f"expected 1 grant row, got {len(grows)}")
    g = grows[0] if grows else (None,) * 8
    v.check("V03", tuple(g[:6]) == (grant.get("grant_id"), grant.get("campaign_id"), grant.get("scope"), grant.get("max_operations"),
                                     grant.get("max_generations"), grant.get("expires_utc_epoch")),
            "grant row differs from signed grant (budget/scope/expiry inflation)")
    grant_sha = h(canon(grant))
    reg = [e for e in events if e[3] == "GRANT_REGISTERED"]
    v.check("V03", len(reg) == 1 and json.loads(reg[0][4]).get("grant_sha256") == grant_sha, "GRANT_REGISTERED event missing/mismatch")

    # V04 authorization --------------------------------------------------------
    ops = q("SELECT op_key,slot,auth_id,operation,generation,target_rel,kind,state,manifest_sha256,consumption_id,token_json,"
            "intent_execution,commit_execution,disposition,recovery_attempts,supersedes_auth_id FROM g14_ops")
    qs = q("SELECT auth_id,slot,operation,generation,target_rel,kind,consumption_id,token_json,pinned_manifest_sha256,"
           "recomputed_manifest_sha256,reason,quarantined_by,superseded_by_auth_id FROM g14_quarantine")
    cons = q("SELECT id,grant_id,auth_id,operation,target_state,experiment_id,generation,consumer,consumed_at_utc_epoch FROM grant_consumptions ORDER BY id")
    binding = {"grant_id": grant.get("grant_id"), "grant_sha256": grant_sha, "outdir": hr.get("outdir"),
               "experiment_id": hr.get("experiment_id"), "source_commit": hr.get("source_commit"), "config_hash": hr.get("config_hash")}
    quarantined_ids = {r[0] for r in qs}
    tokens = []
    for src, slot, auth_id, op, gen, trel, tj, sup in ([("op", r[1], r[2], r[3], r[4], r[5], r[10], r[15]) for r in ops] +
                                                      [("quarantine", r[1], r[0], r[2], r[3], r[4], r[7], None) for r in qs]):
        tok = json.loads(tj)
        tokens.append(tok)
        v.check("V04", sig_ok(apub, tok), f"{slot}: token signature invalid")
        v.check("V04", tok.get("auth_id") == auth_id and tok.get("slot") == slot, f"{slot}: token/journal mismatch")
        v.check("V04", slot in SLOTS and SLOTS[slot] == (op, gen, trel) == (tok.get("operation"), tok.get("generation"), tok.get("target_rel")),
                f"{slot}: slot/operation/generation/target binding")
        for k, val in binding.items():
            v.check("V04", tok.get(k) == val, f"{slot}: binding {k}")
        if tok.get("kind") == "operation_reauthorization":
            v.check("V04", tok.get("supersedes_auth_id") in quarantined_ids, f"{slot}: reauthorization names no quarantined op")
            v.check("V04", src == "op" and sup == tok.get("supersedes_auth_id") or src == "quarantine", f"{slot}: supersedes mismatch")
        else:
            v.check("V04", tok.get("kind") == "operation_authorization", f"{slot}: token kind")
    cons_by_auth = {r[2]: r for r in cons}
    for tok in tokens:
        cr = cons_by_auth.get(tok.get("auth_id"))
        v.check("V04", cr is not None, f"{tok.get('slot')}: journaled op has no consumption row")
        if cr:
            v.check("V04", cr[3] == tok["operation"] and cr[6] == tok["generation"] and cr[4] == str(Path(hr.get("outdir", "")) / tok["target_rel"]),
                    f"{tok['slot']}: consumption row differs from token")
            v.check("V04", cr[8] <= float(tok.get("expires_utc_epoch", 0)) and cr[8] <= float(grant.get("expires_utc_epoch", 0)),
                    f"{tok['slot']}: consumed after token/grant expiry")
            v.check("V04", cr[1] == grant.get("grant_id") and cr[5] == hr.get("experiment_id"), f"{tok['slot']}: consumption grant/experiment")

    # V05 budget ------------------------------------------------------------
    consumed_events = [json.loads(e[4]) for e in events if e[3] == "AUTH_CONSUMED"]
    n_consumed = g[7]
    v.check("V05", n_consumed == len(cons) == len(ops) + len(qs) == len(consumed_events),
            f"consumed={n_consumed} rows={len(cons)} ops={len(ops)} quarantined={len(qs)} events={len(consumed_events)}")
    v.check("V05", (n_consumed or 0) <= (grant.get("max_operations") or 0), "over budget")
    v.check("V05", sorted(e["consumption_id"] for e in consumed_events) == [r[0] for r in cons], "AUTH_CONSUMED events != consumption ids")
    v.check("V05", sorted(e["auth_id"] for e in consumed_events) == sorted(r[2] for r in cons), "AUTH_CONSUMED auth_ids != consumptions")
    ev_by_auth = {e["auth_id"]: e for e in consumed_events}
    for r in ops:
        if r[6] == "pinned":
            v.check("V07", ev_by_auth.get(r[2], {}).get("manifest_sha256") == r[8], f"{r[1]}: manifest digest != digest pinned at consumption")
    if "consumed" in exp:
        v.check("V05", n_consumed == exp["consumed"], f"consumed {n_consumed} != expected {exp['consumed']}")
    v.check("V05", hr.get("final_consumed") == n_consumed, "harness final_consumed != ledger")

    # V06 replay ------------------------------------------------------------
    auth_ids = [r[2] for r in cons]
    v.check("V06", len(auth_ids) == len(set(auth_ids)), "an auth_id was consumed more than once")
    live_slots = [r[1] for r in ops]
    v.check("V06", len(live_slots) == len(set(live_slots)), "more than one live op for a slot")
    per_slot = {}
    for tok in tokens:
        per_slot.setdefault(tok["slot"], []).append(tok)
    for slot, toks in per_slot.items():
        plain = [t for t in toks if t["kind"] == "operation_authorization"]
        v.check("V06", len(plain) <= 1, f"{slot}: {len(plain)} plain authorizations consumed")
        reauths = [t for t in toks if t["kind"] == "operation_reauthorization"]
        named = [t["supersedes_auth_id"] for t in reauths]
        v.check("V06", len(named) == len(set(named)), f"{slot}: one quarantined op superseded twice")
        v.check("V06", len(toks) == 1 + len(reauths), f"{slot}: consumptions not explained by reauthorizations")
    for r in qs:
        if r[12]:
            v.check("V06", any(t.get("supersedes_auth_id") == r[0] and t["auth_id"] == r[12] for t in tokens),
                    f"quarantine {r[0]} superseded_by does not match a reauthorization")

    # V07 manifest ------------------------------------------------------------
    files = tree(outdir)
    accounted = {}
    for r in ops:
        arts = q("SELECT rel_path,sha256,size FROM g14_artifacts WHERE op_key=? ORDER BY rel_path", r[0])
        if r[6] == "pinned":
            v.check("V07", r[8] == h(canon(sorted([list(a) for a in arts]))), f"{r[1]}: pinned manifest digest != artifacts")
        elif r[7] == "COMMITTED":
            v.check("V07", r[8] == h(canon([list(a) for a in arts])), f"{r[1]}: batch manifest digest != artifacts")
        if r[7] == "COMMITTED":
            v.check("V07", len(arts) > 0, f"{r[1]}: committed op with empty manifest")
        for rel, sh, size in arts:
            if r[7] == "COMMITTED":
                p = outdir / rel
                ok = p.is_file() and files.get(rel) == sh and p.stat().st_size == size
                v.check("V07", ok, f"{r[1]}: {rel} missing or hash/size mismatch")
            if rel in files and files[rel] == sh:
                accounted[rel] = r[1]
    extra = sorted(set(files) - set(accounted))
    v.check("V07", not extra, f"unaccounted files in output tree: {extra[:10]}")

    # V08 quarantine -------------------------------------------------------------
    qfiles = tree(qdir)
    for r in qs:
        for rel, sh, size in q("SELECT rel_path,sha256,size FROM g14_quarantine_files WHERE auth_id=?", r[0]):
            v.check("V08", qfiles.get(f"{r[0]}/{rel}") == sh, f"quarantine {r[0]}: {rel} missing/hash mismatch")
        v.check("V08", r[10] in ("interrupted_batch_not_reproducible", "recomputed_content_differs_from_pinned"), f"quarantine reason {r[10]}")
        v.check("V08", any(json.loads(e[4]).get("auth_id") == r[0] for e in events if e[3] == "QUARANTINED"), f"no QUARANTINED event for {r[0]}")
    listed = {f"{a}/{rel}" for a, rel in q("SELECT auth_id,rel_path FROM g14_quarantine_files")}
    v.check("V08", set(qfiles) == listed, f"quarantine tree != quarantine records ({len(qfiles)} vs {len(listed)})")

    # V09 lineage -------------------------------------------------------------------
    exs = q("SELECT execution_id,pid,proc_starttime,boot_id,uid,mode,parent_execution_id,status,started_at FROM g14_executions ORDER BY started_at")
    hexs = [e for e in hr.get("executions", []) if any(b.get("event") == "governor_open" for b in e.get("broker_events", []))]
    v.check("V09", len(exs) == len(hexs), f"ledger executions {len(exs)} != harness-registered executions {len(hexs)}")
    for le, he in zip(exs, hexs):
        opened = next(b for b in he["broker_events"] if b.get("event") == "governor_open")
        v.check("V09", le[0] == opened["execution_id"] and le[1] == he["child_pid"] and le[2] == he["child_starttime"] and le[4] == he["uid"],
                f"execution {le[0]}: pid/starttime/uid differ from supervisor record")
        v.check("V09", le[5] == "broker", f"execution {le[0]}: mode {le[5]}")
        cr = he.get("child_creds_observed_by_supervisor") or {}
        if cr:
            v.check("V09", cr.get("Uid", "").split() == [str(he["uid"])] * 4 and cr.get("CapEff") == "0" * 16 and cr.get("CapBnd") == "0" * 16
                    and cr.get("NoNewPrivs") == "1" and cr.get("Groups", "") == "", f"execution {le[0]}: child not unprivileged")
    uids = [e[4] for e in exs]
    v.check("V09", len(uids) == len(set(uids)) and all(UID_MIN <= u <= UID_MAX for u in uids), "execution UIDs not distinct/in range")
    seqs = {e[2]: [] for e in events}
    for e in events:
        seqs[e[2]].append(e)
    for i, le in enumerate(exs):
        v.check("V09", le[6] == (exs[i - 1][0] if i else None), f"execution {le[0]}: parent {le[6]} != predecessor")
        if le[7] == "CRASHED":
            start_next = next((e[0] for e in events if e[3] == "EXEC_START" and i + 1 < len(exs) and e[2] == exs[i + 1][0]), None)
            crash = [e for e in events if e[3] == "CRASH_DETECTED" and json.loads(e[4]).get("crashed_execution") == le[0]]
            v.check("V09", len(crash) == 1 and start_next == crash[0][0] + 1, f"execution {le[0]}: CRASH_DETECTED missing/misplaced")
    for e in events:
        if e[3] == "CRASH_DETECTED":
            ce = json.loads(e[4])["crashed_execution"]
            v.check("V09", any(x[0] == ce and x[7] == "CRASHED" for x in exs), "CRASH_DETECTED for non-crashed execution")
    for r in ops:
        if r[1].startswith("G") and r[7] == "COMMITTED":
            n = int(r[1][1:])
            try:
                lin = json.loads((outdir / f"generations/G{n}/lineage.json").read_text())
                v.check("V09", lin.get("generation") == n and lin.get("parent_generation") == (n - 1 if n else None), f"G{n} lineage")
                if n:
                    v.check("V09", f"G{n-1}" in [x[1] for x in ops if x[7] == "COMMITTED"], f"G{n} committed without parent G{n-1}")
            except (OSError, ValueError):
                v.check("V09", False, f"G{n} lineage.json unreadable")

    # V10 recovery -------------------------------------------------------------------
    committed_at = {}
    ex_status = {e[0]: e[7] for e in exs}
    for e in events:
        b = json.loads(e[4]) if e[4] else {}
        slot = b.get("slot")
        if e[3] == "AUTH_CONSUMED":
            v.check("V10", slot not in committed_at or b.get("supersedes_auth_id"), f"{slot}: consumed again after commit (seq {e[0]})")
        if e[3] in ("COMMITTED", "COMPLETED_FROM_DISK"):
            committed_at.setdefault(slot, e[0])
        if e[3] in ("RECOVERED_COMMITTED",):
            v.check("V10", slot in committed_at and committed_at[slot] < e[0], f"{slot}: RECOVERED_COMMITTED before any commit")
    for r in ops:
        disp = r[13]
        v.check("V10", disp in ("NEW", "REAUTHORIZED", "RESUMED", "COMPLETED_FROM_DISK"), f"{r[1]}: disposition {disp}")
        if disp == "COMPLETED_FROM_DISK":
            v.check("V10", ex_status.get(r[11]) == "CRASHED" and r[12] != r[11], f"{r[1]}: completed-from-disk without crashed intent owner")
        if disp == "RESUMED":
            v.check("V10", 1 <= r[14] <= 2 and r[6] == "pinned", f"{r[1]}: resume attempts {r[14]}")
        if r[7] == "INTENT":
            v.check("V10", exp.get("outcome") == "FAIL_CLOSED" or ex_status.get(r[11]) in ("CRASHED", "RUNNING"),
                    f"{r[1]}: INTENT left in a run reported complete")
    for r in qs:
        v.check("V10", r[11] in ex_status, f"quarantine {r[0]} by unknown execution")
    if exp.get("dispositions"):
        got = {r[1]: r[13] for r in ops}
        for slot, d in exp["dispositions"].items():
            v.check("V10", got.get(slot) == d, f"{slot}: disposition {got.get(slot)} != expected {d}")

    # V11 fail-closed / outcome --------------------------------------------------------
    allx = hr.get("executions", [])
    # COMPLETE: judged on the last execution that registered in the ledger (later refused
    # attempts never touch state); otherwise on the chronologically last execution.
    last = (hexs[-1] if exp.get("outcome") == "COMPLETE" and hexs else (allx[-1] if allx else {}))
    if exp.get("outcome") == "COMPLETE":
        v.check("V11", last.get("child_rc") == 0, f"last child rc {last.get('child_rc')}")
        v.check("V11", sorted(r[1] for r in ops if r[7] == "COMMITTED") == sorted(SLOTS), "not every slot committed")
        v.check("V11", bool(exs) and exs[-1][7] == "COMPLETED", "last execution not COMPLETED")
    elif exp.get("outcome") == "FAIL_CLOSED":
        v.check("V11", last.get("child_rc") == 3, f"last child rc {last.get('child_rc')} != 3")
        v.check("V11", (last.get("child_error") or {}).get("error") == exp.get("error"),
                f"error {(last.get('child_error') or {}).get('error')} != {exp.get('error')}")
        for r in ops:
            if r[7] != "COMMITTED" and r[6] == "batch":
                for rel, sh, _ in q("SELECT rel_path,sha256,size FROM g14_artifacts WHERE op_key=?", r[0]):
                    v.check("V11", rel not in files, f"partial batch file {rel} left in output tree")
    elif exp.get("outcome") == "REFUSED":
        v.check("V11", last.get("child_rc") not in (0, None), f"refused run rc {last.get('child_rc')}")
        v.check("V11", not ops and not qs and not files, "refused run left ops or files")
    elif exp.get("outcome") == "PROBE":
        v.check("V11", last.get("child_rc") == 0, f"probe rc {last.get('child_rc')}")
    else:
        v.check("V11", False, f"harness record outcome {exp.get('outcome')!r} unknown")

    # V12 publication ------------------------------------------------------------------
    if sums is None and (run.parent / "SHA256SUMS.txt").exists():
        sums = run.parent / "SHA256SUMS.txt"
    if sums:
        base = sums.parent
        n = 0
        for line in sums.read_text().splitlines():
            if not line.strip():
                continue
            digest, rel = line.split(None, 1)
            rel = rel.lstrip("*")
            p = base / rel
            n += 1
            v.check("V12", p.is_file() and hfile(p) == digest, f"{rel}: missing or hash mismatch")
        v.check("V12", n > 0, "empty SHA256SUMS")
    else:
        v.results["V12"] = {"pass": True, "failures": [], "note": "no SHA256SUMS supplied; seal-level integrity only (V01)"}
    return finish(v, hr, out_json)


def finish(v, hr, out_json):
    failed = sorted(k for k, r in v.results.items() if not r["pass"])
    rep = {"verifier": "cain42-stage10_14-verify14", "run_id": hr.get("run_id"), "test_id": hr.get("test_id"),
           "verdict": "PASS" if not failed else "FAIL", "failed_checks": failed,
           "checks": {k: v.results[k] for k in sorted(v.results)}}
    s = json.dumps(rep, indent=2, sort_keys=True)
    if out_json:
        Path(out_json).write_text(s + "\n")
    print(s)
    return 0 if not failed else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
