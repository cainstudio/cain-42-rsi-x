#!/usr/bin/env python3
"""BEFORE/AFTER for the Stage 10.12 `already_consumed_for_target` restart rejection with the
committed pre-10.13 code (106f5ea / 73f2edd have identical runner+governance code).

P1: legacy grant-mode run_all() on a clean export. It commits prereg + G0..G5 and then
    crashes on the pre-existing FileNotFoundError (inventions/candidates) — a real crash.
P2: fresh process, same ledger + outdir. run_all() starts from the top, so its first
    protected mutation is the preregistration write again; the grant ledger sees the
    same (grant, operation, target, generation) tuple and refuses it.
Expected: P2 rc=1 with {"error": "already_consumed_for_target", "protected_mutation":
"preregistration_write"} and no new consumption.

Usage: python3 auth_rejection_repro_before_fix.py --repo REPO --work NEW_DIR --out RESULT.json
"""
import argparse
import json
import sqlite3
import subprocess
import sys
from pathlib import Path


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", required=True)
    ap.add_argument("--work", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--commit", default="106f5ea")
    a = ap.parse_args()
    w = Path(a.work)
    w.mkdir(parents=True, exist_ok=False)
    tree = w / f"tree_{a.commit}"
    tree.mkdir()
    subprocess.run(f"git -C {a.repo} archive {a.commit} | tar -x -C {tree}", shell=True, check=True)
    db, key, out = w / "ledger.db", w / "key", w / "out"
    key.write_bytes(b"0123456789abcdef0123456789abcdef")
    sys.path.insert(0, str(tree / "experiments/governed_rsi_42/stage_06/src"))
    from grant_ledger import GrantLedger
    GrantLedger(str(db)).register_grant({"grant_id": "g1", "campaign_id": "camp", "scope": "dev", "max_operations": 100,
                                         "max_generations": 100, "expires_utc_epoch": 4102444800})
    runner = w / "runner.py"
    runner.write_text(f"import sys\nsys.path.insert(0,{str(tree)!r})\nfrom run_rsix import run_all\nfrom pathlib import Path\n"
                      f"run_all(Path({str(out)!r}))\n")
    env = {"PATH": "/usr/bin:/bin", "RSIX_REQUIRE_GUARDED_MUTATION": "1", "RSIX_GRANT_ID": "g1", "RSIX_EXPERIMENT_ID": "exp",
           "RSIX_CONFIG_HASH": "cfg", "RSIX_SOURCE_COMMIT": "c1", "CAIN42_TRUSTED_LEDGER_PATH": str(db),
           "CAIN42_TRUSTED_AUTH_KEY_PATH": str(key), "RSIX_AUTH_NOW_UTC": "1000"}

    def count():
        c = sqlite3.connect(db)
        n = c.execute("SELECT COUNT(*) FROM grant_consumptions").fetchone()[0]
        c.close()
        return n
    p1 = subprocess.run([sys.executable, str(runner)], env=env, capture_output=True, text=True, timeout=300)
    n1 = count()
    p2 = subprocess.run([sys.executable, str(runner)], env=env, capture_output=True, text=True, timeout=300)
    n2 = count()
    last = p2.stderr.strip().splitlines()[-1] if p2.stderr.strip() else ""
    try:
        err = json.loads(last)
    except ValueError:
        err = {"raw": last}
    res = {"commit": a.commit, "p1_rc": p1.returncode, "p1_stderr_tail": p1.stderr[-400:], "consumptions_after_p1": n1,
           "p2_rc": p2.returncode, "p2_error": err, "consumptions_after_p2": n2,
           "g1_committed_before_restart": (out / "generations/G1/lineage.json").exists()}
    res["reproduced"] = p2.returncode == 1 and err.get("error") == "already_consumed_for_target" and \
        err.get("protected_mutation") == "preregistration_write" and n1 == n2
    # ---------------- AFTER: same scenario on the Stage 10.13 code ----------------
    # P1 commits prereg+G0..G5 and is then killed (fault point after_commit:G5 = SIGKILL
    # to itself, i.e. the same "crash after G5" position as above). P2 is a fresh process
    # on the SAME ledger and SAME output directory.
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import common
    rs = common.RunSetup(w / "after")
    c1 = rs.spawn("after_p1", rs.env(fault="after_commit:G5"))
    rc1 = c1.wait()
    s1 = rs.snapshot()
    c2 = rs.spawn("after_p2_same_ledger_same_outdir", rs.env())
    rc2 = c2.wait()
    s2 = rs.snapshot()
    out2 = common.bp.tail(c2.stdout_path, 4000)
    consumed_by_p2 = [o[0] for o in s2["ops"] if o[5] == s2["executions"][-1][0]]
    after = {"ledger": str(rs.ledger), "outdir": str(rs.outdir), "p1_rc": rc1, "p2_rc": rc2,
             "consumptions_after_p1": len(s1["consumptions"]), "consumptions_after_p2": len(s2["consumptions"]),
             "recovered_without_consumption": [l.split(":")[0].strip() for l in out2.splitlines() if "RECOVERED_COMMITTED" in l],
             "consumed_by_p2": consumed_by_p2, "p2_stderr_tail": common.bp.tail(c2.stderr_path, 400)}
    after["fixed"] = rc1 == -9 and rc2 == 0 and after["consumptions_after_p1"] == 7 and after["consumptions_after_p2"] == 8 \
        and consumed_by_p2 == ["analysis"]
    res = {"before": res, "after": after, "reproduced": res["reproduced"], "fixed": after["fixed"]}
    Path(a.out).write_text(json.dumps(res, indent=2) + "\n")
    print(json.dumps({"before": {k: res["before"][k] for k in ("reproduced", "p1_rc", "p2_rc", "p2_error", "consumptions_after_p1", "consumptions_after_p2")},
                      "after": {k: after[k] for k in ("fixed", "p1_rc", "p2_rc", "consumptions_after_p1", "consumptions_after_p2", "consumed_by_p2")}}))
    return 0 if res["reproduced"] and res["fixed"] else 1


if __name__ == "__main__":
    sys.exit(main())
