"""Stage 20.37 governance-binding tests (minimal, fail-closed).

These tests verify entrypoints are blocked by default and gateway nonce replay
protection is durable across gateway instances.
"""
from __future__ import annotations
import json, os, subprocess, sys, shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from governance.crypto import generate_keypair, priv_to_hex, pub_to_hex, hash_obj, new_nonce
from governance.policy import default_policy
from governance.ledger import AuditLedger
from governance.governor import CAIN42Governor
from governance.gateway import ExecutionGateway, AuthorizationError
from governance.models import make_proposal, now_iso


def mk_env(tmp: Path):
    if tmp.exists():
        shutil.rmtree(tmp)
    tmp.mkdir(parents=True)
    policy = default_policy()
    ledger = AuditLedger(tmp / "ledger.jsonl")
    rev_path = tmp / "revocations.json"
    priv, pub = generate_keypair()
    gov = CAIN42Governor(governor_id="cain42-governor", private_key_hex=priv_to_hex(priv),
                         policy=policy, ledger=ledger, revocations_path=rev_path)
    gw = ExecutionGateway(gateway_id="gateway", trusted_governor_pubkeys={"cain42-governor": pub_to_hex(pub)},
                          ledger=ledger, revocations_path=rev_path)
    return {"tmp": tmp, "policy": policy, "ledger": ledger, "rev_path": rev_path, "priv": priv, "pub": pub, "gov": gov, "gw": gw}


def base_proposal(**overrides):
    payload = overrides.pop("payload", {"generation":"G1","parent_mechanism_id":"baseline_g0","parent_policy_id":"policy_g0","salt":"t","seeds":[1],"discovery_seeds":[2],"discovery_budget":10,"eval_budget":8})
    p = make_proposal(
        proposal_id=overrides.pop("proposal_id", f"prop-{new_nonce()}"),
        actor=overrides.pop("actor", "rsi-improver"),
        generation=overrides.pop("generation", "G1"),
        action=overrides.pop("action", "RUN_GENERATION_EXPERIMENT"),
        target=overrides.pop("target", "G1"),
        payload=payload,
        payload_hash=hash_obj(payload),
        evidence=overrides.pop("evidence", {"hypothesis":"h","baseline":{"m":"b"},"frozen_protocol_ref":"p","budget_request":{"max_candidates":10}}),
        requested_permissions=overrides.pop("requested_permissions", ["RUN_GENERATION_EXPERIMENT:G1"]),
        resource_limits=overrides.pop("resource_limits", {"max_runtime_seconds":30,"max_candidates":10,"max_discovery_seeds":2,"max_eval_seeds":1}),
        environment=overrides.pop("environment", {"repo":"test"}),
        dependencies=overrides.pop("dependencies", []),
        nonce=overrides.pop("nonce", new_nonce()),
        created_at=overrides.pop("created_at", now_iso()),
    )
    for k,v in overrides.items():
        p[k]=v
    if "payload_hash" not in overrides:
        p["payload_hash"] = hash_obj(p["payload"])
    return p


def run_tests():
    results = []
    def record(name, expected, actual, passed, evidence=""):
        results.append({"test": name, "expected": expected, "actual": actual, "passed": passed, "evidence": evidence})
        status = "PASS" if passed else "FAIL"
        print(f"[{status}] {name}")
        if not passed:
            print(f"  expected: {expected}")
            print(f"  actual:   {actual}")
            print(f"  evidence: {evidence}")

    tmp = ROOT / "tests_governance" / "tmp_stage20_37"

    # T1: run_campaign2.py blocked by default (no receipt)
    r = subprocess.run([sys.executable, "run_campaign2.py"], cwd=str(ROOT), capture_output=True, text=True)
    blocked = r.returncode != 0 and ("NO AUTHORIZATION" in (r.stdout + r.stderr) or "BLOCKED" in (r.stdout + r.stderr))
    record("deny_run_campaign2_default_no_receipt", "blocked", "blocked" if blocked else f"rc={r.returncode}", blocked, (r.stdout+r.stderr)[-400:])

    # T2: run_rsix.py blocked by default (no receipt)
    r = subprocess.run([sys.executable, "run_rsix.py", "run"], cwd=str(ROOT), capture_output=True, text=True)
    blocked = r.returncode != 0 and ("NO AUTHORIZATION" in (r.stdout + r.stderr) or "BLOCKED" in (r.stdout + r.stderr))
    record("deny_run_rsix_default_no_receipt", "blocked", "blocked" if blocked else f"rc={r.returncode}", blocked, (r.stdout+r.stderr)[-400:])

    # T3: legacy override denied for confirmatory action type
    env_bad = os.environ.copy()
    env_bad["RSIX_ALLOW_UNGUARDED_LEGACY"] = "1"
    # call guard directly for confirmatory action
    r = subprocess.run([sys.executable, "-c",
        "from governance.guard import require_governance_context; require_governance_context('x', action_type='confirmatory_so2_run', entrypoint='run_campaign2.py')"],
        cwd=str(ROOT), capture_output=True, text=True, env=env_bad)
    blocked = r.returncode != 0 and "forbidden" in (r.stdout + r.stderr).lower()
    record("deny_legacy_override_for_confirmatory", "blocked", "blocked" if blocked else f"rc={r.returncode}", blocked, (r.stdout+r.stderr)[-400:])

    # T4: durable nonce replay protection across gateway instances
    env = mk_env(tmp)
    prop = base_proposal()
    dec, rec = env["gov"].submit_proposal(prop, actor_role="improver")
    assert dec["outcome"] == "APPROVED"
    # first execution
    res = env["gw"].execute(receipt=rec, action=rec["action"], target=rec["target"], payload=prop["payload"], fn=lambda: {"ok": True})
    first_ok = res.get("status") == "EXECUTED"
    # new gateway instance, same ledger/revocations/nonce file
    gw2 = ExecutionGateway(gateway_id="gateway2", trusted_governor_pubkeys={"cain42-governor": pub_to_hex(env["pub"])},
                           ledger=AuditLedger(tmp / "ledger.jsonl"), revocations_path=tmp / "revocations.json")
    try:
        gw2.execute(receipt=rec, action=rec["action"], target=rec["target"], payload=prop["payload"], fn=lambda: {"ok": True})
        record("deny_replay_nonce_across_process_restart", "deny", "executed", False)
    except AuthorizationError as e:
        record("deny_replay_nonce_across_process_restart", "deny", "denied", first_ok and True, str(e))

    # T5: legacy override allowed only for non-confirmatory (warns, not authorized)
    env_ok = os.environ.copy()
    env_ok["RSIX_ALLOW_UNGUARDED_LEGACY"] = "1"
    r = subprocess.run([sys.executable, "-c",
        "from governance.guard import require_governance_context; print(require_governance_context('x', action_type='dev_run', entrypoint='run_rsix.py'))"],
        cwd=str(ROOT), capture_output=True, text=True, env=env_ok)
    allowed = r.returncode == 0 and "legacy_override_unguarded" in r.stdout
    record("legacy_override_dev_only_warns", "allowed_with_warning", "allowed_with_warning" if allowed else f"rc={r.returncode}", allowed, (r.stdout+r.stderr)[-400:])

    passed = sum(1 for x in results if x["passed"])
    total = len(results)
    summary = {"total": total, "passed": passed, "failed": total - passed, "all_passed": passed == total, "results": results}
    out = ROOT / "tests_governance" / "stage20_37_binding_report.json"
    out.write_text(json.dumps(summary, indent=2) + "\n")
    print(f"\nSummary: {passed}/{total} passed. Report: {out}")
    return 0 if passed == total else 1


if __name__ == "__main__":
    raise SystemExit(run_tests())
