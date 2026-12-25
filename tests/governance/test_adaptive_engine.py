"""The engine `adaptive` (Stage 20.33): separate state objects, no names, no leakage, and a search that can be replayed."""
import dataclasses, json, random
from dataclasses import asdict
import pytest
import run_rsix
from improver.adaptive_improver import engine, state
from improver.adaptive_improver.families import FAMILIES, play, start_solver
from improver.governance import authorization as gov
from improver.improvement_engine import adaptive
from verification.ledger_verifier import item_exam_spec, item_spec_hash, verify
from verification.replay_adaptive import replay


def search(start, salt="t", knowledge=None):
    tasks = lambda n: adaptive.suite(salt, "dev", n // len(FAMILIES))
    return engine.search(start, tasks, random.Random(5), lambda s, batch: [play(t, s) for t in batch], knowledge)


@pytest.mark.parametrize("seed", ["ab" * 32, "0" * 64])
def test_two_separately_written_programs_draw_the_same_exam(seed):
    own, _, digest = gov.exam_tasks({"rule": "paired_gate.v3", "seed": seed})
    other = item_exam_spec(seed)
    assert [asdict(t) for t in own] == other and item_spec_hash(other) == digest


def test_names_do_not_influence_the_search():
    plain, named = search(start_solver()), search({**start_solver(), "id": "certified-best-solver-v99"})
    assert plain["best"]["weights"] == named["best"]["weights"] and plain["knowledge"].sha256 == named["knowledge"].sha256


def test_equal_budget_with_and_without_knowledge():
    first = search(start_solver())
    assert {first["task_runs"], search(start_solver(), "u", first["knowledge"])["task_runs"]} == {324}


def test_knowledge_holds_no_solver_and_cannot_be_changed():
    k = search(start_solver())["knowledge"]
    assert "weight" not in json.dumps(k.dump()) and all(x >= 0 for part in (k.effectiveness.feature_seen, k.uncertainty.feature_square) for x in part)
    with pytest.raises(dataclasses.FrozenInstanceError):
        k.policy.explore = 1.0
    assert state.load(k.dump()).sha256 == k.sha256


@pytest.mark.parametrize("change", [{"permission": "adopt"}, {"schema": "x"}, {"policy": {"explore": 5, "step": 1, "trust": 40}},
                                    {"allocation": {"total": 10 ** 6}}, {"uncertainty": {}}])
def test_malformed_knowledge_is_refused(change):
    with pytest.raises((ValueError, TypeError, KeyError)):
        state.load({**state.Knowledge().dump(), **change})


def test_generation_can_be_replayed_and_forged_counts_are_found(tmp_path):
    g = run_rsix.open_governance(tmp_path, "local-dev", "adaptive")
    solver, policy = start_solver(), run_rsix.first_policy("adaptive")
    run_rsix.start_lineage(g, solver, policy, "adaptive")
    run_rsix.run_generation(1, solver, policy, "salt", tmp_path, [11], [7], governance=g, engine="adaptive")
    export = g.ledger.export()
    assert verify(export)["ok"] and replay(export, "salt")["ok"]
    assert not replay(export, "another salt")["ok"]
