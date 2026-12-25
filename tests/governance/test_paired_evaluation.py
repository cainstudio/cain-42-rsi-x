"""Shared rewards and arm order must cut noise without helping any candidate."""
import random, statistics
import pytest
from improver.evaluation_engine import evaluator as ev
from improver.improvement_engine.gate import GATE_V2, paired_gate
from improver.invention_engine.sandbox import compile_program, run_choose_arm
from verification.ledger_verifier import gate_problem

SCAN = ("def choose_arm(n_arms, budget, pull, rng):\n    best = 0\n    top = -1.0\n    for i in range(budget // 2):\n"
        "        arm = {arm}\n        r = pull(arm) + pull(arm)\n        if r > top:\n            top = r\n            best = arm\n    return best\n")
FORWARD, BACKWARD = SCAN.format(arm="i"), SCAN.format(arm="n_arms - 1 - i")


def play(code, task, name="x", seed=0):
    """Trusted test programs only, without the sandbox."""
    oracle, rng = ev.make_oracle(task, seed, name, ev.PAIRED)
    choice = run_choose_arm(compile_program(code), n_arms=task.n, budget=task.budget, pull=oracle.pull, rng_seed=rng.randrange(2**31))
    return {"uid": task.uid, "domain": task.domain, "quality": task.qualities[oracle.real(choice)]}


def test_names_and_arm_numbers_change_nothing():
    tasks = ev.make_task_suite("p", "t", 20)
    first = [play(FORWARD, t) for t in tasks]
    assert first == [play(FORWARD, t, "another id") for t in tasks] == [play(BACKWARD, t) for t in tasks]
    assert first != [play(FORWARD, t, seed=1) for t in tasks]
    params = {"id": "a", "kind": "param", "strategy": "ucb"}
    a, b = ([ev.solve_task(t, {**params, "id": i}, 0, ev.PAIRED)["quality"] for t in tasks] for i in "ab")
    assert a == b


def test_rewards_do_not_depend_on_what_was_pulled_before():
    task = ev.make_task_suite("p", "t", 1)[0]
    one, two = (ev.make_oracle(task, 0, "x", ev.PAIRED)[0] for _ in "ab")
    a = [one.pull(3), one.pull(3), one.pull(5), one.pull(5)]
    b = [two.pull(3), two.pull(5), two.pull(3), two.pull(5)]
    assert [a[0], a[2], a[1], a[3]] == b


def test_average_score_is_the_same_as_without_pairing():
    tasks = ev.make_task_suite("p", "mean", 700); m = {"id": "a", "kind": "param", "strategy": "ucb"}
    old, new = ([ev.solve_task(t, m, 0, p)["quality"] for t in tasks] for p in (None, ev.PAIRED))
    d = [x - y for x, y in zip(old, new)]
    assert abs(statistics.fmean(d)) < 3.5 * statistics.stdev(d) / len(d) ** .5


def rows(values): return [{"uid": str(i), "domain": GATE_V2["domains"][i // 240], "quality": v} for i, v in enumerate(values)]


def test_gate_refuses_a_copy_and_any_other_task_count():
    rng = random.Random(1); parent = rows([rng.random() for _ in range(720)])
    better = [{**r, "quality": r["quality"] + .05 + rng.uniform(-.1, .1)} for r in parent]
    assert not paired_gate(parent, parent, GATE_V2)["eligible"]
    assert paired_gate(better, parent, GATE_V2)["eligible"]
    lucky = [{**r, "quality": r["quality"] + (.05 if i % 5 == 0 else -.0035)} for i, r in enumerate(parent)]
    assert paired_gate(better, parent, GATE_V2, 50)["eligible"] and paired_gate(lucky, parent, GATE_V2, 1)["z"] < paired_gate(lucky, parent, GATE_V2, 9)["z"]
    assert paired_gate(better[:240] * 1, parent[:240], GATE_V2)["reason"] == "wrong_task_count"  # a family left out
    for n in (0, 3, 717, 719):
        assert paired_gate(better[:n], parent[:n], GATE_V2)["reason"] == "wrong_task_count"


def test_offline_verifier_computes_the_same_gate():
    rng = random.Random(2); parent = rows([rng.random() for _ in range(720)]); results = set()
    receipt = lambda r, pairing="paired.v1": {"task": {"pairing": pairing}, "result": {"rows": r}}
    for shift in (-.02, 0, .005, .01, .02, .03):
        for _ in range(5):
            new = [{**r, "quality": r["quality"] + shift + rng.gauss(0, .27)} for r in parent]
            for attempt in (1, 2, 7):
                eligible = paired_gate(new, parent, GATE_V2, attempt)["eligible"]; results.add(eligible)
                assert eligible == (gate_problem("paired_gate.v2", receipt(new), receipt(parent), attempt) is None)
    assert results == {True, False}
    assert gate_problem("paired_gate.v2", receipt(new, None), receipt(parent)) == "wrong pairing"


def test_unknown_pairing_is_refused():
    with pytest.raises(ValueError, match="unknown_pairing"):
        ev.evaluate_mechanism({"id": "a", "kind": "param"}, ev.make_task_suite("p", "t", 1), [0], pairing="other")
