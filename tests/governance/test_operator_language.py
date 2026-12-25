"""Made operators: same search when unused, bounded always, and data only."""
import random
import pytest
from improver import operator_language as O
from improver.adaptive_improver.families import rng_of, start_solver
from improver.meta_improver import policy as P, search as R, yields as Y


def run(search, policy, family="PACK", name="t"):
    return search(start_solver(), Y.supply(family, name, "develop"), rng_of("op-test", family, name), Y.measure, policy)


@pytest.mark.parametrize("family", ["PACK", "JOBS", "LINK"])
def test_without_shares_it_is_the_known_search(family):
    for seed in range(3):
        genes = P.original()["genes"] if not seed else {g: random.Random(seed).random() for g in P.GENES}
        a, b = run(R.search, P.make(genes, 0, None), family), run(O.search, O.make({**O.original()["genes"], **genes}), family); assert a["best"] == b["best"] and a["task_runs"] == b["task_runs"]


def test_random_operators_stay_in_bounds_and_in_budget():
    for seed in range(40):
        r = random.Random(seed); p = O.make({g: r.random() for g in O.GENES}); at = [0]
        def measure(s, tasks): assert all(R.Solvers.low <= w <= R.Solvers.high for w in s["weights"]); return [r.random() for _ in tasks]
        out = O.search(start_solver(), lambda n: at.__setitem__(0, at[0] + n) or [0] * n, r, measure, p); assert out["task_runs"] <= P.RUNS and at[0] <= P.RUNS
        assert any("made" in o for x in out["records"] for o in x["tried"])


def test_the_language_works_on_its_own_policies():
    r = random.Random(1); out = O.search(O.original(), lambda n: [0] * n, r, lambda p, t: [p["genes"]["made0_share"] + r.random() / 100 for _ in t], O.original(), space=O.Space); O.check(out["best"]); assert out["best"]["genes"]["made0_share"] > 0


@pytest.mark.parametrize("bad", [None, {}, {**O.original(), "code": "x"}, {**O.original(), "id": "x"}, {**O.original(), "genes": {**O.original()["genes"], "budget": 1.0}}, {**O.original(), "genes": {**O.original()["genes"], "made0_noise": 2.0}}, {**O.original(), "genes": {**O.original()["genes"], "made0_noise": float("nan")}}])
def test_anything_else_is_refused(bad):
    with pytest.raises(ValueError): O.check(bad)
