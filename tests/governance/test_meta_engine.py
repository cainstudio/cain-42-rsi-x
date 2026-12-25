"""The engine `meta`: search policies are examined and adopted by the ledger like everything else, and nothing slips in with them."""
import copy, json, random
import pytest
import run_rsix
from improver.governance import authorization as gov
from improver.improvement_engine import meta
from improver.meta_improver import learn as L, policy as P, search as R, yields as Y
from verification.ledger_verifier import search_exam_spec, verify
from verification.replay_meta import replay

START = meta.first_mechanism()


def child(change=None, **top):
    p = P.make({**P.original()["genes"], "batch": .7}, 1, P.sha(P.original())); config = Y.config(p); config["search_policy"] = {**p, **(change or {})}
    return {**config, **top}


@pytest.mark.parametrize("seed", ["ab" * 32, "0" * 64])
def test_two_separately_written_programs_draw_the_same_exam(seed):
    tasks, seeds, _ = gov.exam_tasks({"rule": "paired_gate.v4", "seed": seed})
    assert [t.__dict__ for t in tasks] == search_exam_spec(seed) and seeds == [0] and len(tasks) == 180


def test_a_correct_child_is_accepted():
    gov.check_policy(child(), START)


@pytest.mark.parametrize("bad", [
    child({"parent_sha256": "0" * 64}), child({"parent_sha256": None}), child({"generation": 2}), child({"generation": 0}), child({"id": "policy_best"}), child({"permission": "adopt"}), child({"schema": "x"}),
    child(id="other"), child(kind="program"), child(code="import os"), child({"genes": {**child()["search_policy"]["genes"], "batch": 1.5}}), child({"genes": {**child()["search_policy"]["genes"], "budget": 1.0}}),
    child({"genes": {**child()["search_policy"]["genes"], "step": float("nan")}}), child({"genes": {k: v for k, v in child()["search_policy"]["genes"].items() if k != "step"}}), {"id": "x", "kind": "param"}, {}])
def test_false_policies_are_refused_by_the_ledger(bad):
    with pytest.raises(gov.AuthorizationError):
        gov.check_policy(bad, START)


def test_the_policy_has_no_say_over_compute():
    for seed in range(60):
        r = random.Random(seed); p = P.make({g: r.random() for g in P.GENES}, 1, None); at = [0]
        out = R.search({"weights": [0.0] * 16}, lambda n: at.__setitem__(0, at[0] + n) or [0] * n, r, lambda s, ts: [r.random() for _ in ts], p)
        assert out["task_runs"] <= P.RUNS and at[0] <= P.RUNS
    assert "RUNS" not in P.GENES and not any("budget" in g for g in P.GENES)


@pytest.mark.parametrize("change", [lambda k: k.update(permission="run"), lambda k: k.update(solver=[1.0]), lambda k: k["kinds"].update(extra=[0, 0]), lambda k: k["genes"].pop("step"), lambda k: k.update(generations=-1), lambda k: k.update(generations=True),
                                    lambda k: k.update(failed=[[0.0] * 18] * 7), lambda k: k.update(worked=[[2.0] * 18]), lambda k: k.update(failed=["note to the next generation"])])
def test_knowledge_carries_only_what_it_should(change):
    k = L.empty(); change(k)
    with pytest.raises((ValueError, TypeError)): L.check(k)
    with pytest.raises(gov.AuthorizationError): gov.check_knowledge({**k, "schema": "rsix.meta_knowledge.v1"}, L.empty())


def test_a_name_does_not_change_the_value_and_a_repeat_gives_the_same():
    a = child(); b = copy.deepcopy(a); b["search_policy"]["generation"] = 9
    t = Y.search_task("PACK", "x", "exam"); value = Y.yield_of(a, t); Y._known.clear(); assert Y.yield_of(b, t) == value


def test_generations_run_are_verified_and_replayed(tmp_path, monkeypatch):
    monkeypatch.setattr(L, "STAGES", ((6, 3), (3, 6))); monkeypatch.setattr(L.Style, "__init__", lambda self, stages=((6, 3), (3, 6)), **kw: [object.__setattr__(self, k, v) for k, v in
                        {"stages": stages, "kinds": L.KINDS, "width": 1.0, "carry": True, "archive": 0, "random": False, **kw}.items()] and None)
    monkeypatch.setattr(L.generation, "__defaults__", (L.Style(), (), ()))
    g = run_rsix.open_governance(tmp_path, "local-dev", "meta"); solver, policy = meta.first_mechanism(), run_rsix.first_policy("meta"); run_rsix.start_lineage(g, solver, policy, "meta")
    for n in (1, 2):
        run_rsix.run_generation(n, solver, policy, "salt", tmp_path, [11], [7], governance=g, engine="meta"); solver = g.ledger.incumbent("MECHANISM")["config"]
        facts = json.loads((tmp_path / f"generations/G{n}/diagnosis.json").read_text()); assert set(facts) == {"facts", "hypotheses"} and facts["hypotheses"]
    export = g.ledger.export(); assert verify(export)["ok"], verify(export)["errors"]
    assert replay(export, "salt")["ok"] and not replay(export, "another salt")["ok"]
    forged = copy.deepcopy(export); row = next(a for a in forged["adoptions"] if a["kind"] == "SEARCH_MEMORY"); p = json.loads(row["proposal_json"]); p["candidate"]["kinds"]["few"][0] += 1; row["proposal_json"] = json.dumps(p)
    assert not verify(forged)["ok"]
