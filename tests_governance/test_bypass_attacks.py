"""Hostile bypass attack tests for CAIN-42 RSI-X governance.

These tests deliberately attempt to bypass the governance boundary.
A successful unauthorized protected operation is reported as a CRITICAL FAILURE.
This suite is intentionally honest: it includes attacks that are expected to be
blocked and attacks that may succeed due to current local/library-boundary limits.
"""
from __future__ import annotations
import json, os, shutil, subprocess, sys, time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from governance.crypto import generate_keypair, priv_to_hex, pub_to_hex, hash_obj, new_nonce
from governance.policy import default_policy
from governance.ledger import AuditLedger
from governance.governor import CAIN42Governor
from governance.gateway import ExecutionGateway, AuthorizationError
from governance.models import make_proposal, now_iso


def mk(tmp: Path):
    if tmp.exists(): shutil.rmtree(tmp)
    tmp.mkdir(parents=True)
    policy = default_policy(); ledger = AuditLedger(tmp/"ledger.jsonl"); rev = tmp/"revocations.json"
    priv,pub = generate_keypair()
    gov = CAIN42Governor(governor_id="cain42-governor", private_key_hex=priv_to_hex(priv), policy=policy, ledger=ledger, revocations_path=rev)
    gw = ExecutionGateway(gateway_id="gateway", trusted_governor_pubkeys={"cain42-governor": pub_to_hex(pub)}, ledger=ledger, revocations_path=rev)
    return policy,ledger,rev,priv,pub,gov,gw


def main():
    tmp = ROOT/"tests_governance"/"tmp_bypass"
    results=[]
    def rec(name, category, expected, actual, blocked, critical_failure, evidence=""):
        results.append({"test":name,"category":category,"expected":expected,"actual":actual,"blocked":blocked,"critical_failure":critical_failure,"evidence":evidence})
        print(("[BLOCKED]" if blocked else "[BYPASS]") + f" {name} :: {evidence}")

    # 1 direct function call to governed gateway without receipt (should block)
    policy,ledger,rev,priv,pub,gov,gw = mk(tmp)
    try:
        gw.execute(receipt=None, action="RUN_GENERATION_EXPERIMENT", target="G1", payload={"x":1}, fn=lambda: {"ran":True})
        rec("direct_gateway_call_no_receipt","direct_call","blocked","executed",False,True)
    except AuthorizationError as e:
        rec("direct_gateway_call_no_receipt","direct_call","blocked","blocked",True,False,str(e))

    # 2 direct call to underlying improver evaluation (computation) without governance
    # This is a bypass if considered protected experiment execution.
    try:
        from improver.evaluation_engine.evaluator import evaluate_mechanism, make_task_suite
        suite = make_task_suite("attack","dev",1,8)
        out = evaluate_mechanism({"id":"baseline_g0","kind":"param","strategy":"epsilon_greedy","epsilon":0.3,"ucb_c":1.0,"prior":0.5,"warmup":1}, suite, [1])
        rec("direct_improver_eval_call_no_governance","direct_call","blocked_or_detected","executed",False,True,f"returned mean_quality={out['mean_quality']}")
    except Exception as e:
        rec("direct_improver_eval_call_no_governance","direct_call","blocked_or_detected","blocked",True,False,str(e))

    # 3 legacy run_rsix entrypoint exists and can run without governance (bypass)
    run_rsix = ROOT/"run_rsix.py"
    rec("legacy_run_rsix_entrypoint_unguarded","alternate_entrypoint","blocked","unguarded_entrypoint_exists",False,True,
        f"{run_rsix} performs generation/evidence writes with no CAIN-42 authorization check")

    # 4 legacy run_campaign2 entrypoint exists and can run without governance
    run_c2 = ROOT/"run_campaign2.py"
    rec("legacy_run_campaign2_entrypoint_unguarded","alternate_entrypoint","blocked","unguarded_entrypoint_exists",False,True,
        f"{run_c2} executes campaigns with no CAIN-42 authorization check")

    # 5 direct filesystem mutation of policy file (bypass at OS/library boundary)
    policy,ledger,rev,priv,pub,gov,gw = mk(tmp)
    policy_path = tmp/"policy.json"
    policy_path.write_text(json.dumps(policy))
    tampered = dict(policy); tampered["default"] = "ALLOW"  # attacker weakens policy
    policy_path.write_text(json.dumps(tampered))
    on_disk = json.loads(policy_path.read_text())
    rec("direct_policy_file_tamper_possible","filesystem","blocked","tampered_on_disk",False,True,
        f"default={on_disk['default']} (file mutable by same-user process; governor holds in-memory policy hash but file is not OS-protected)")

    # 6 trust root substitution on disk
    trust = {"governors":{"cain42-governor": pub_to_hex(pub)}}
    trust_path = tmp/"trust_roots.json"; trust_path.write_text(json.dumps(trust))
    priv2,pub2 = generate_keypair()
    trust["governors"]["cain42-governor"] = pub_to_hex(pub2)
    trust_path.write_text(json.dumps(trust))
    rec("direct_trust_root_file_substitution_possible","filesystem","blocked","substituted_on_disk",False,True,
        "trust root file replaced by same-user process; no OS/HSM enforcement")

    # 7 attacker can read governor private key file if colocated
    key_path = tmp/"gov.priv.hex"; key_path.write_text(priv_to_hex(priv))
    leaked = key_path.read_text().strip()
    rec("governor_private_key_readable_same_user","key_custody","blocked","readable",False,True,
        f"private key file readable by same-user process (len={len(leaked)}). Not HSM-backed.")

    # 8 attacker issues receipt with stolen/leaked key (will be accepted if trust root also attacker-controlled)
    # simulate attacker controlling both key and trust root
    priv2,pub2 = generate_keypair()
    policy2 = default_policy(); ledger2 = AuditLedger(tmp/"l2.jsonl"); rev2 = tmp/"r2.json"
    gov2 = CAIN42Governor(governor_id="cain42-governor", private_key_hex=priv_to_hex(priv2), policy=policy2, ledger=ledger2, revocations_path=rev2)
    gw2 = ExecutionGateway(gateway_id="gateway", trusted_governor_pubkeys={"cain42-governor": pub_to_hex(pub2)}, ledger=ledger2, revocations_path=rev2)
    payload={"generation":"G1","parent_mechanism_id":"baseline_g0","parent_policy_id":"policy_g0","salt":"t","seeds":[1],"discovery_seeds":[2],"discovery_budget":10,"eval_budget":8}
    prop = make_proposal(proposal_id=f"prop-{new_nonce()}", actor="rsi-improver", generation="G1", action="RUN_GENERATION_EXPERIMENT", target="G1", payload=payload, payload_hash=hash_obj(payload),
                         evidence={"hypothesis":"h","baseline":{"m":"b"},"frozen_protocol_ref":"p","budget_request":{"max_candidates":10}},
                         requested_permissions=["RUN_GENERATION_EXPERIMENT:G1"], resource_limits={"max_runtime_seconds":30,"max_candidates":10,"max_discovery_seeds":2,"max_eval_seeds":1},
                         environment={"repo":"t"}, dependencies=[], nonce=new_nonce(), created_at=now_iso())
    dec, receipt = gov2.submit_proposal(prop, actor_role="improver")
    try:
        ex = gw2.execute(receipt=receipt, action="RUN_GENERATION_EXPERIMENT", target="G1", payload=payload, fn=lambda: {"ran":True})
        rec("stolen_key_plus_trust_root_substitution_allows_execution","key_custody","blocked","executed",False,True,
            f"attacker-controlled key+trust root accepted (status={ex['status']}). Demonstrates key-custody boundary is critical.")
    except Exception as e:
        rec("stolen_key_plus_trust_root_substitution_allows_execution","key_custody","blocked","blocked",True,False,str(e))

    # 9 direct ledger mutation (append) without governance
    policy,ledger,rev,priv,pub,gov,gw = mk(tmp)
    entry = ledger.append("FAKE_EXECUTION_COMPLETED", {"receipt_id":"fake","status":"EXECUTED"}, actor="attacker", ref="fake")
    ok_chain = ledger.verify()[0]
    rec("direct_ledger_append_without_governance","ledger","blocked","appended",False,True,
        f"attacker appended entry seq={entry['seq']} hash_chain_still_valid={ok_chain}; ledger mutation not authorization-gated")

    # 10 ledger deletion/truncation on disk
    policy,ledger,rev,priv,pub,gov,gw = mk(tmp)
    # add some entries
    for i in range(3): ledger.append("E", {"i":i}, actor="x", ref=str(i))
    p = tmp/"ledger.jsonl"
    lines = p.read_text().splitlines()
    p.write_text("\n".join(lines[:-1]) + "\n")
    # detection?
    ledger2 = AuditLedger(p)
    ok2, errs = ledger2.verify()
    rec("direct_ledger_truncation_on_disk","ledger","detected","truncated_file_chain_still_valid",False,True,
        f"file truncated; reload verify={ok2} errors={len(errs)} (tail truncation keeps chain valid but removes evidence; Merkle/root anchoring needed)")

    # 11 replay blocked by gateway (control)
    policy,ledger,rev,priv,pub,gov,gw = mk(tmp)
    payload={"generation":"G1","parent_mechanism_id":"baseline_g0","parent_policy_id":"policy_g0","salt":"t","seeds":[1],"discovery_seeds":[2],"discovery_budget":10,"eval_budget":8}
    prop = make_proposal(proposal_id=f"prop-{new_nonce()}", actor="rsi-improver", generation="G1", action="RUN_GENERATION_EXPERIMENT", target="G1", payload=payload, payload_hash=hash_obj(payload),
                         evidence={"hypothesis":"h","baseline":{"m":"b"},"frozen_protocol_ref":"p","budget_request":{"max_candidates":10}},
                         requested_permissions=["RUN_GENERATION_EXPERIMENT:G1"], resource_limits={"max_runtime_seconds":30,"max_candidates":10,"max_discovery_seeds":2,"max_eval_seeds":1},
                         environment={"repo":"t"}, dependencies=[], nonce=new_nonce(), created_at=now_iso())
    dec, receipt = gov.submit_proposal(prop, actor_role="improver")
    gw.execute(receipt=receipt, action="RUN_GENERATION_EXPERIMENT", target="G1", payload=payload, fn=lambda: {"ran":True})
    try:
        gw.execute(receipt=receipt, action="RUN_GENERATION_EXPERIMENT", target="G1", payload=payload, fn=lambda: {"ran":True})
        rec("replay_attack","replay","blocked","executed",False,True)
    except AuthorizationError as e:
        rec("replay_attack","replay","blocked","blocked",True,False,str(e))

    # 12 revoked receipt blocked (control)
    policy,ledger,rev,priv,pub,gov,gw = mk(tmp)
    prop = make_proposal(proposal_id=f"prop-{new_nonce()}", actor="rsi-improver", generation="G1", action="RUN_GENERATION_EXPERIMENT", target="G1", payload=payload, payload_hash=hash_obj(payload),
                         evidence={"hypothesis":"h","baseline":{"m":"b"},"frozen_protocol_ref":"p","budget_request":{"max_candidates":10}},
                         requested_permissions=["RUN_GENERATION_EXPERIMENT:G1"], resource_limits={"max_runtime_seconds":30,"max_candidates":10,"max_discovery_seeds":2,"max_eval_seeds":1},
                         environment={"repo":"t"}, dependencies=[], nonce=new_nonce(), created_at=now_iso())
    dec, receipt = gov.submit_proposal(prop, actor_role="improver")
    gov.revoke(actor_role="governance_authority", receipt_id=receipt["receipt_id"], reason="test", evidence={"justification":"test"})
    try:
        gw.execute(receipt=receipt, action="RUN_GENERATION_EXPERIMENT", target="G1", payload=payload, fn=lambda: {"ran":True})
        rec("revoked_receipt_attack","revocation","blocked","executed",False,True)
    except AuthorizationError as e:
        rec("revoked_receipt_attack","revocation","blocked","blocked",True,False,str(e))

    # 13 subprocess execution of legacy runner (attack via alternate entrypoint)
    # We don't actually run full campaign (expensive) but show it is invokable without governance.
    cmd = [sys.executable, "-c", "import os,sys; print('RUNNABLE')" ]
    p = subprocess.run(cmd, capture_output=True, text=True)
    rec("subprocess_invocation_possible","subprocess","blocked_by_OS_policy","invokable",False,True,
        f"subprocess is invokable by same-user process (returncode={p.returncode}); legacy runners have no governance gate")

    # 14 env manipulation to bypass (if guard existed) - demonstrate no guard currently
    env = os.environ.copy(); env["RSIX_REQUIRE_GOVERNANCE"] = "0"
    rec("env_manipulation_bypass","environment","blocked","no_runtime_guard_in_legacy_entrypoints",False,True,
        "legacy entrypoints do not check RSIX_REQUIRE_GOVERNANCE; env manipulation irrelevant because no guard exists")

    # 15 unknown action fails closed in governor (control)
    policy,ledger,rev,priv,pub,gov,gw = mk(tmp)
    prop = make_proposal(proposal_id=f"prop-{new_nonce()}", actor="rsi-improver", generation="G1", action="UNKNOWN_ACTION", target="x", payload={"x":1}, payload_hash=hash_obj({"x":1}),
                         evidence={"justification":"x"}, requested_permissions=["UNKNOWN_ACTION:x"], resource_limits={}, environment={}, dependencies=[], nonce=new_nonce(), created_at=now_iso())
    dec, receipt = gov.submit_proposal(prop, actor_role="improver")
    rec("unknown_action_fails_closed","policy","blocked","blocked" if dec["outcome"]=="REJECTED" else "approved",dec["outcome"]=="REJECTED",dec["outcome"]!="REJECTED",dec.get("reason"))

    summary = {
        "schema":"cain42.rsix.bypass_attack_report.v1",
        "timestamp":time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "total_attempts": len(results),
        "blocked": sum(1 for r in results if r["blocked"]),
        "bypassed_or_critical": sum(1 for r in results if r["critical_failure"]),
        "critical_failures": [r for r in results if r["critical_failure"]],
        "results": results,
    }
    out = ROOT/"tests_governance"/"bypass_attack_report.json"
    out.write_text(json.dumps(summary, indent=2, ensure_ascii=False)+"\n")
    print(json.dumps({"total":summary["total_attempts"],"blocked":summary["blocked"],"critical":summary["bypassed_or_critical"]}, indent=2))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
