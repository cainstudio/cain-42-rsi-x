"""The manifest of a run says only what its evidence says, and no run counts for more than its evidence allows."""
import json, sys
import pytest
from .conftest import ROOT, commit, module, ok, put, sh
S = json.loads((ROOT / "governance/schemas/rsix.experiment_manifest.v1.schema.json").read_text()); G = __import__("improver.governance.campaign_gate", fromlist=["x"])
M = module("experiment_manifest", ROOT / "verification/experiment_manifest.py")
TOLD = {"generation_id": "G6", "parent_generation": "G5", "candidate_id": "c1", "dataset_id": "probe", "dataset_sha256": "a" * 64, "train_evaluation_separation": "by name", "random_seed": 7, "hyperparameters": {"width": 0.1}, "search_configuration": {"arms": 2},
        "candidate_count": 2, "retry_count": 0, "failure_count": 0, "result": 0.5, "confidence_interval": [0.4, 0.6], "statistical_analysis": "t interval"}


def go(w, told=None, kind="exploratory", how="run", n=2, **more):
    said = json.dumps({"verdict": "ok", **({"experiment": told} if told is not None else {})}); token = w.token(how, n, said, kind=kind, **more); r = w.run(token, env=w.wit); f = w.place() / "experiment_manifest.json"
    return r, json.loads(f.read_text()) if f.exists() else None


def check(w, manifest, **change):
    place = w.place(); w.exported = getattr(w, "exported", None) or w.export(); kw = {"trust": w.trust, "repo": w.repo, "protocol": w.p, "export": w.exported, "files": place / "repo", "log": place / "output.txt", "witness_log": "".join(json.dumps(e) + "\n" for e in w.witness_log()), **change}
    args = [x for k, v in kw.items() if v is not None for x in ("--" + k.replace("_", "-"), v if k in ("repo", "files", "log") else w.path(v))]; r = sh(sys.executable, "-I", "-B", ROOT / "verification/experiment_manifest.py", "check", w.path(manifest), kw.pop("receipt", None) or place / "receipt.json", *args, cwd=w.tmp); return r.returncode, json.loads(r.stdout)


def leaves(x, at=()):
    if isinstance(x, dict) and x:
        for k, v in x.items(): yield from leaves(v, (*at, k))
    else: yield at, x


def test_the_real_runner_writes_a_manifest_that_can_be_checked(w, attack):
    r, m = go(w, TOLD); assert r.returncode == 0 and "REQUIRES_REVIEW" in r.stdout, r.stdout + r.stderr; code, said = check(w, m); assert (code, said["result"], said["decision"]) == (0, "PASS", "REQUIRES_REVIEW"), said
    assert m["outcome"]["evaluation_count"] == 2 and m["source"]["commit"] == w.commit and m["reported"] == TOLD and m["measured"]["cpu_seconds"] > 0 and m["measured"]["gpu_seconds"] == {"unavailable": "not measured"} and m["protocol"]["preregistration_sha256"] == {"unavailable": "not a confirmatory run"}
    G.fits_schema(m, S); tried = 0
    for path, value in leaves(m):
        if path[0] == "measured": continue                      # not covered by the ledger, and the answer says so
        other = value + 1 if type(value) in (int, float) else (not value) if type(value) is bool else "x" if value is None or isinstance(value, str) else [value]
        code, said = check(w, put(path, other)(m)); tried += 1; attack("experiment manifest", f"changed: {'.'.join(path)}", "FAIL", said["reasons"]); assert (code, said["result"], said["decision"]) == (1, "FAIL", "INVALID_EXPERIMENT"), (path, said)
    assert tried > 35
    for name, bad in {"field removed": {k: v for k, v in m.items() if k != "limits"}, "field added": {**m, "approved": True}, "version": {**m, "schema": "rsix.experiment_manifest.v2"}, "list": [], "text": '{"schema": "rsix.experiment_manifest.v1", "schema": "x"}', "not a number": '{"schema": NaN}', "broken": "{"}.items():
        if isinstance(bad, dict):
            with pytest.raises(G.NoPermit): G.fits_schema(bad, S)
        code, said = check(w, bad); attack("experiment manifest", name, "FAIL", said["reasons"]); assert (code, said["result"]) == (1, "FAIL"), name
    for gone in ("trust", "export", "witness_log"):
        code, said = check(w, m, **{gone: None}); attack("experiment manifest", f"missing: {gone}", "BLOCKED_AUTHORIZATION", said["decision"]); assert (code, said["result"], said["decision"]) == (2, "INDETERMINATE", "BLOCKED_AUTHORIZATION"), (gone, said)
    for other in (None, b"{}"):
        with pytest.raises(M.V.Bad, match="campaign_result_is_not_the_one"): M.derive(w.receipt(), w.p, w.repo, other, {})
    f = w.place() / "repo/campaign_result.json"; f.write_text(f.read_text().replace("0.5", "0.9")); code, said = check(w, put(["reported", "result"], 0.9)(m)); attack("experiment manifest", "better result written afterwards", "FAIL", said["reasons"]); assert (code, said["decision"]) == (1, "INVALID_EXPERIMENT")


@pytest.mark.parametrize("name,told", [("unknown field", {"approved": True}), ("text as number", {"result": "0.5"}), ("yes as number", {"candidate_count": True}), ("interval turned round", {"confidence_interval": [1, 0]}), ("short hash", {"dataset_sha256": "ab"}), ("no object", [1])])
def test_wrong_reports_give_no_manifest(w, attack, name, told):
    r, m = go(w, told, kind="rehearsal"); attack("experiment manifest", f"program reports: {name}", "no manifest", r.stdout); assert m is None and "INVALID_EXPERIMENT" in r.stdout and "no manifest" in r.stdout


@pytest.mark.parametrize("kind,how,n,why", [("rehearsal", "run", 2, "a rehearsal is no evidence"), ("exploratory", "fail", 1, "not completed"), ("exploratory", "swallow", 12, "over the limit"), ("exploratory", "die", 1, "not completed")])
def test_runs_that_are_no_evidence(w, attack, kind, how, n, why):
    r, m = go(w, kind=kind, how=how, n=n); attack("experiment manifest", f"{kind}, {how}", "INVALID_EXPERIMENT", r.stdout); assert "INVALID_EXPERIMENT" in r.stdout and why in r.stdout, r.stdout; assert m["reported"]["result"] == {"unavailable": "not reported by the program"}
    code, said = check(w, m); assert said["decision"] == "INVALID_EXPERIMENT" and why in " ".join(said["reasons"]), said


def test_a_confirmatory_run_has_to_report_everything():
    good = {"kind": "confirmatory", "outcome": {"state": "COMPLETED", "within_limits": True, "evaluation_count": 2}, "reported": dict(TOLD)}; assert M.decide(good, "PASS")[0] == "REQUIRES_REVIEW"
    for k in M.CONFIRMATORY: assert M.decide(put(["reported", k], {"unavailable": "x"})(good), "PASS") == ("INVALID_EXPERIMENT", [f"not reported: {k}"])
    assert M.decide(good, "FAIL")[0] == "INVALID_EXPERIMENT" and M.decide(good, "INDETERMINATE")[0] == "BLOCKED_AUTHORIZATION" and "ACCEPT" not in (ROOT / "verification/experiment_manifest.py").read_text().split('"""', 2)[2]
    assert M.decide({**good, "outcome": {**good["outcome"], "evaluation_count": 0}}, "PASS")[0] == "INVALID_EXPERIMENT"


COPIES = ("verification/first_campaign_code", "experiments/baseline_snapshot/code")
LAUNDER = """import importlib.util, json, subprocess, sys
from pathlib import Path
root = Path(__file__).resolve().parents[2]; how, copy = sys.argv[1:3]; code = root / copy
ASK = "import sys; sys.path.insert(0, %r)\\nfrom improver.evaluation_engine import evaluator as E\\nprint(E.evaluate_mechanism({'id': 'x', 'kind': 'param'}, E.make_task_suite('x', 'dev', 1), [1])['mean_quality'])" % str(code)
if how == "import": exec(ASK)
if how == "path": s = importlib.util.spec_from_file_location("E", code / "improver/evaluation_engine/evaluator.py"); m = importlib.util.module_from_spec(s); sys.modules["E"] = m; s.loader.exec_module(m); print(m.evaluate_mechanism({"id": "x", "kind": "param"}, m.make_task_suite("x", "dev", 1), [1])["mean_quality"])
if how == "subprocess": print(subprocess.run([sys.executable, "-B", "-c", ASK], check=True, capture_output=True, text=True).stdout)
if how == "made up": pass
Path("campaign_result.json").write_text(json.dumps({"verdict": "better", "experiment": {"result": 0.9}}))
"""


@pytest.mark.parametrize("how,copy_", [(h, c) for h in ("import", "path", "subprocess") for c in COPIES] + [("made up", COPIES[0])])
def test_an_approved_program_gets_no_numbers_from_an_engine_copy(w, attack, how, copy_):
    """The program is committed, approved and started by the launcher. Only the copy of the engine that it reaches for is not there, or its work is not counted."""
    (w.repo / "experiments/probe/launder.py").write_text(LAUNDER); w.commit = commit(w.repo); assert (w.repo / copy_ / "improver/evaluation_engine/evaluator.py").exists()
    if how != "made up": assert float(ok(sh(sys.executable, "-B", "experiments/probe/launder.py", how, copy_, cwd=w.repo)).strip()) > 0; (w.repo / "campaign_result.json").unlink()      # outside the launcher the copies do calculate: a known limit
    t = w.token(kind="rehearsal", target={"entrypoint": "experiments/probe/launder.py", "arguments": [how, copy_]}); r = w.run(t); attack("copied evaluator", f"approved program, {how}, {copy_}", "no evidence", r.stdout); assert "INVALID_EXPERIMENT" in r.stdout, r.stdout + r.stderr
    if how == "made up": assert r.returncode == 0 and "no evaluation was counted" in r.stdout
    else: assert r.returncode == 1 and w.receipt()["execution_accounting"]["terminal_state"] == "FAILED" and any(x in (w.place() / "output.txt").read_text() for x in ("ImportError: cannot import name 'evaluator'", "FileNotFoundError", "CalledProcessError"))
    assert not [n for n, h in w.receipt()["outputs"]["files"].items() if h == "deleted"]


def test_an_engine_copy_cannot_be_the_target(w, attack):
    r = w.cli("freeze", w.path(w.protocol(target={"entrypoint": "experiments/baseline_snapshot/code/run_rsix.py", "arguments": ["run"]}))); attack("copied evaluator", "engine copy as target", "refused", r.stderr); assert r.returncode == 3 and "target_is_an_unguarded_engine_copy" in r.stderr
    (w.repo / "governance/execution_paths.json").write_text("{}"); r = w.cli("freeze", w.path(w.protocol())); attack("copied evaluator", "list of execution paths emptied", "refused", r.stderr); assert r.returncode == 3 and "list_of_execution_paths_unusable" in r.stderr
