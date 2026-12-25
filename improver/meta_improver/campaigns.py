"""Preregistered campaigns: a protocol is written, checked, frozen, approved by someone else, run once, and checked again.

    draft -> validated -> frozen -> authorized -> running -> completed -> verified          (or: interrupted, failed, aborted)

Freezing is not permission. Permission is an EXECUTE approval in the existing ledger (improver/governance/authorization.py) for exactly
this protocol, code, task definition and resource limit. In production it must be signed with a key this program does not hold.
A campaign never adopts anything: its best policy still has to pass the governed loop's own exam and adoption approval.
"""
from __future__ import annotations
import hashlib, json, os, re, uuid
from pathlib import Path
from improver.governance import authorization as gov
from . import lineages as M, learn as L, policy as P, worlds as W, yields as Y

ROOT = Path(__file__).resolve().parents[2]
SCHEMA = "rsix.protocol.v1"
CODE = ("improver/meta_improver/*.py", "improver/meta_improver/*.c", "improver/adaptive_improver/families.py", "improver/adaptive_improver/engine.py", "improver/improvement_engine/gate.py")
TASK_CODE = ("improver/adaptive_improver/families.py", "improver/meta_improver/worlds.py", "improver/meta_improver/player.c", "improver/improvement_engine/gate.py")
TEXT = {"question", "hypothesis", "primary_outcome", "baseline", "evaluation", "seed_protocol", "stopping_rule", "failure_conditions", "exclusion_criteria", "primary_test",
        "interval_method", "effect_size", "multiple_comparisons", "missing_results", "outliers", "sensitivity_analysis", "decision_rule", "training_and_test_separation", "sample_size_reason",
        "proposer", "approver", "limits_of_the_claim"}
LISTS = {"secondary_outcomes", "controls"}
OTHER = {"schema", "name", "kind", "version", "amends", "amendment_reason", "strategies", "lineages_per_strategy", "searches_per_lineage", "runs_per_search", "learning_families", "held_out_families",
         "harder_tasks", "test_variants_per_family", "transfers", "player", "code_sha256", "written", "approver_key_sha256"}
FIELDS = TEXT | LISTS | OTHER
LIMITS = {"lineages_per_strategy": (2, 40), "searches_per_lineage": (1000, 50000), "test_variants_per_family": (5, 1000)}
REHEARSAL = {"lineages_per_strategy": 2, "searches_per_lineage": 2400, "test_variants_per_family": 5}     # the most that may run on a self-made approval


class CampaignError(ValueError):
    """Refused. The message names the reason."""


def need(ok, reason):
    if not ok:
        raise CampaignError(reason)


def code_hashes(patterns=CODE):
    return {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest() for g in patterns for p in sorted(ROOT.glob(g))}


def strategy_definition(name):
    style, why = M.STYLES[name]
    return {"hypothesis": why, "stages": [list(s) for s in style.stages], "kinds": list(style.kinds), "width": style.width, "carry": style.carry, "archive": style.archive, "random": style.random}


def validate(p) -> str:
    """Return the digest of a complete and consistent protocol; refuse everything else."""
    need(isinstance(p, dict), "protocol_is_not_an_object")
    missing, extra = sorted(FIELDS - set(p)), sorted(set(p) - FIELDS)
    need(not missing, f"missing:{','.join(missing)}"); need(not extra, f"unknown:{','.join(map(str, extra))}")
    need(p["schema"] == SCHEMA, "bad_schema")
    for k in sorted(TEXT):
        need(isinstance(p[k], str) and len(p[k].strip()) >= 3 and not re.search(r"\b(todo|tbd|fixme)\b", p[k], re.I), f"empty:{k}")
    for k in sorted(LISTS):
        need(isinstance(p[k], list) and p[k] and all(isinstance(x, str) and x.strip() for x in p[k]), f"empty:{k}")
    need(isinstance(p["name"], str) and M.NAMES.fullmatch(p["name"]), "bad_name")
    need(p["kind"] in ("rehearsal", "exploratory", "confirmatory"), "bad_kind")
    need((p["kind"] == "confirmatory") == p["name"].startswith("confirm-"), "name_and_kind_disagree")
    need(p["approver"].strip().lower() != p["proposer"].strip().lower(), "proposer_cannot_approve")
    need(type(p["version"]) is int and p["version"] >= 1 and (p["version"] == 1) == (p["amends"] is None) == (p["amendment_reason"] is None), "bad_version")
    need(p["version"] == 1 or (isinstance(p["amends"], str) and re.fullmatch("[0-9a-f]{64}", p["amends"]) and isinstance(p["amendment_reason"], str) and p["amendment_reason"].strip()), "amendment_needs_origin_and_reason")
    for k, (low, high) in LIMITS.items():
        need(type(p[k]) is int and low <= p[k] <= high, f"out_of_range:{k}")
    if p["kind"] == "rehearsal":
        need(all(p[k] <= v for k, v in REHEARSAL.items()), "too_large_for_a_rehearsal")
    need(p["runs_per_search"] == P.RUNS, "compute_per_search_is_fixed")
    s = p["strategies"]
    need(isinstance(s, list) and s and all(isinstance(x, dict) and set(x) == {"id", "definition"} and isinstance(x["id"], str) for x in s), "bad_strategies")
    ids = [x["id"] for x in s]
    need(len(set(ids)) == len(ids), "duplicate_strategy")
    need("random" in ids and len(ids) >= 2, "random_control_missing")
    for x in s:
        need(x["id"] in M.STYLES, f"unknown_strategy:{x['id']}"); need(x["definition"] == strategy_definition(x["id"]), f"strategy_differs_from_the_code:{x['id']}")
        need(L.cost(M.STYLES[x["id"]][0]) + M.EXAM <= p["searches_per_lineage"], f"budget_too_small:{x['id']}")
    shown = [M.canon({k: v for k, v in x["definition"].items() if k != "hypothesis"}) for x in s]
    need(len(set(shown)) == len(shown), "strategies_do_not_differ")
    need(p["learning_families"] == list(Y.FAMILIES), "bad_learning_families")
    need(p["held_out_families"] == list(W.HELD_OUT) and not set(p["held_out_families"]) & set(p["learning_families"]), "bad_held_out_families")
    need(isinstance(p["harder_tasks"], str) and p["harder_tasks"].strip(), "empty:harder_tasks")
    need(p["transfers"] == [], "transfers_need_their_own_campaign")
    need(p["player"] == "CompiledPlayer", "bad_player")
    need(isinstance(p["code_sha256"], dict) and p["code_sha256"] == code_hashes(), "code_differs_from_protocol")
    key = p["approver_key_sha256"]
    need(key is None if p["kind"] == "rehearsal" else isinstance(key, str) and re.fullmatch("[0-9a-f]{64}", key), "approver_key_must_be_named_except_in_a_rehearsal")
    need(isinstance(p["written"], str) and re.fullmatch(r"20\d\d-\d\d-\d\d", p["written"]), "bad_date")
    try:
        return M.digest(p)
    except (TypeError, ValueError) as exc:
        raise CampaignError("not_canonical") from exc


# --- freezing: an append-only, hash-chained registry of digests; a changed protocol is a new version, never the old one
def registry(folder):
    path, before, out = Path(folder) / "registry.jsonl", "0" * 64, []
    for line in path.read_text().splitlines() if path.exists() else []:
        try:
            e = json.loads(line)
        except ValueError as exc:
            raise CampaignError("registry_damaged") from exc
        need(isinstance(e, dict) and e.get("sha256") == M.digest({k: v for k, v in e.items() if k != "sha256"}) and e.get("before") == before, "registry_damaged")
        before = e["sha256"]; out.append(e)
    return out


def freeze(folder, p):
    folder = Path(folder); digest = validate(p); entries = [e for e in registry(folder) if e["name"] == p["name"]]
    if entries and entries[-1]["protocol_sha256"] == digest:
        return digest
    need(p["version"] == len(entries) + 1, "frozen_protocol_cannot_change_without_a_new_version")
    need(not entries or p["amends"] == entries[-1]["protocol_sha256"], "amendment_of_another_protocol")
    target = folder / f"{p['name']}.v{p['version']}.json"
    with open(target, "x") as f:
        f.write(json.dumps(p, indent=1) + "\n")
    before = registry(folder)[-1]["sha256"] if registry(folder) else "0" * 64
    body = {"name": p["name"], "version": p["version"], "protocol_sha256": digest, "amends": p["amends"], "reason": p["amendment_reason"], "written": p["written"], "before": before}
    with open(folder / "registry.jsonl", "a") as f:
        f.write(M.canon({**body, "sha256": M.digest(body)}) + "\n"); f.flush(); os.fsync(f.fileno())
    return digest


def frozen(folder, name):
    """The newest frozen version, checked against the registry and against the code as it is now."""
    entries = [e for e in registry(folder) if e["name"] == name]; need(entries, "not_frozen")
    e = entries[-1]; path = Path(folder) / f"{name}.v{e['version']}.json"; need(path.exists(), "frozen_protocol_missing")
    try:
        p = json.loads(path.read_text())
    except ValueError as exc:
        raise CampaignError("frozen_protocol_changed") from exc
    need(M.digest(p) == e["protocol_sha256"], "frozen_protocol_changed"); validate(p)
    return p, e["protocol_sha256"]


# --- permission: one approval for exactly this work
def head(ledger):
    return ledger.export()["events"][-1]["hash"]


def scope(p, digest, commit, ledger_head, attempt=1):
    limits = {"ledger_head": ledger_head, "searches": len(p["strategies"]) * p["lineages_per_strategy"] * p["searches_per_lineage"], "runs_per_search": p["runs_per_search"], "test_variants": 9 * p["test_variants_per_family"]}
    return {"candidate_id": f"campaign:{p['name']}:v{p['version']}", "candidate_code_sha256": digest, "task_spec_sha256": M.digest(code_hashes(TASK_CODE)),
            "policy_sha256": M.digest(limits), "repo": "cainstudio/cain-42-rsi-x", "commit": commit, "generation": attempt, "parent_generation": None}


def plan(p, digest):
    return M.manifest(p["name"], [s["id"] for s in p["strategies"]], p["lineages_per_strategy"], p["searches_per_lineage"], None, digest if p["kind"] == "confirmatory" else None)


def executions(ledger, digest):
    """Every start of this protocol and how it ended, from the ledger's own history."""
    out = {}
    for row in ledger.export()["events"]:
        e = json.loads(row["body_json"]); name = e.get("execution_id", "")
        if name.startswith(f"campaign-{digest}-"):
            out[name] = {"START": "STARTED", "FINISH": e.get("state"), "UNKNOWN": "UNKNOWN"}[e["event"]]
    return out


def wanted(folder, name, approver, commit):
    """Check everything and say exactly what has to be approved. The approval holds for this state of the ledger only."""
    p, digest = frozen(folder, name); ledger = approver.ledger
    if isinstance(approver, gov.LocalDevApprover):
        need(p["kind"] == "rehearsal", "only_a_rehearsal_may_run_without_an_outside_approval")
    else:
        need(hashlib.sha256(ledger.public_key.encode()).hexdigest() == p["approver_key_sha256"], "not_the_approver_named_in_the_protocol")
    need(Y.player().__name__ == p["player"], "compiled_player_not_available")
    ledger.recover(); before = executions(ledger, digest)
    need("COMPLETED" not in before.values(), "campaign_already_completed"); need("STARTED" not in before.values(), "campaign_already_running")
    need("FAILED" not in before.values(), "campaign_failed_and_stays_failed")
    attempt, now = len(before) + 1, head(ledger)                              # going on after an interruption needs a new approval
    return p, digest, now, scope(p, digest, commit, now, attempt), {"protocol": p, "protocol_sha256": digest, "ledger_head": now, "attempt": attempt, "earlier_attempts": before}


def begin(folder, name, approver, commit):
    """Use up one approval and record the start, in one transaction. Without it nothing runs."""
    p, digest, now, scope_, detail = wanted(folder, name, approver, commit)
    auth = approver.approve(gov.EXECUTE, scope_, detail); execution = f"campaign-{digest}-{scope_['generation']}"
    approver.ledger.begin_execution(auth, execution_id=execution, bound_head=now, **scope_)
    return p, digest, {"execution_id": execution, "authorization_id": auth["authorization_id"], "scope": scope_}


def finish(ledger, run, result, failures=0):
    s = run["scope"]
    body = {"schema": "rsix.campaign_receipt.v1", "receipt_id": uuid.uuid4().hex, "candidate": {"id": s["candidate_id"], "code_sha256": s["candidate_code_sha256"]}, "task": {"task_spec_sha256": s["task_spec_sha256"]},
            "policy": {"sha256": s["policy_sha256"]}, "evaluator_commit": s["commit"], "generation": s["generation"], "parent_generation": None,
            "execution": {"authorization": {"execution_id": run["execution_id"], "authorization_id": run["authorization_id"]}, "n_failures": failures}, "result": result}
    return ledger.finish_execution(run["execution_id"], {**body, "receipt_hash": gov._sha256(body)})


def result_of(folder, p, digest):
    """Everything a finished campaign must contain, recomputed from its files."""
    expected = plan(p, digest); found, records = M.load(Path(folder) / p["name"])
    need(found == json.loads(M.canon(expected)), "campaign_differs_from_protocol")
    for row in expected["lineages"]:
        style = M.STYLES[row["arm"]][0]; rs = records[row["id"]]
        need(rs and rs[-1]["spent"] + L.cost(style) + M.EXAM > p["searches_per_lineage"] >= rs[-1]["spent"], f"lineage_incomplete:{row['id']}")
    path = Path(folder) / p["name"] / "test.json"; need(path.exists(), "test_missing"); test = json.loads(path.read_text())
    seen = {(r["family"], r["shift"], r["variant"]) for r in test["rows"]}
    want = {(f, s, i) for f, s in [*[(f, False) for f in (*Y.FAMILIES, *W.HELD_OUT)], *[(f, True) for f in Y.FAMILIES]] for i in range(p["test_variants_per_family"])}
    need(seen == want and len(test["rows"]) == len(want), "test_incomplete")
    return {"protocol_sha256": digest, "lineages": {k: v[-1]["sha256"] for k, v in records.items()}, "test_sha256": hashlib.sha256(path.read_bytes()).hexdigest()}, records, test["rows"]


def state(folder, name, ledger=None):
    try:
        p, digest = frozen(folder, name)
    except CampaignError as exc:
        return {"state": "draft" if str(exc) == "not_frozen" else "invalid", "reason": str(exc)}
    runs = executions(ledger, digest) if ledger else {}
    last = list(runs.values())[-1] if runs else None
    if last == "COMPLETED":
        stored = [json.loads(r["receipt_json"]) for r in ledger.export()["receipts"]]
        try:
            result, _, _ = result_of(folder, p, digest); ok = any(r.get("result") == result for r in stored)
        except (CampaignError, ValueError, OSError) as exc:
            return {"state": "results_do_not_match_receipt", "reason": str(exc), "protocol_sha256": digest}
        return {"state": "verified" if ok else "results_do_not_match_receipt", "protocol_sha256": digest, "runs": runs}
    return {"state": {None: "frozen", "STARTED": "running", "UNKNOWN": "interrupted", "FAILED": "failed"}[last], "protocol_sha256": digest, "runs": runs}
