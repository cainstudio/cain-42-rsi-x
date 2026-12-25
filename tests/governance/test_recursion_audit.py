"""The forensic check of the recursion experiment finds what it is there to find."""
import copy, importlib, sys
import pytest
from improver.meta_improver import campaigns as C, policy as P
sys.path.insert(0, str(C.ROOT / "evidence/rsix/stage20/stage20.33-meta-learning"))
audit = importlib.import_module("audit_recursion")


def good():
    first = P.original(); a = P.make({**first["genes"], "batch": .7}, 1, P.sha(first)); b = P.make({**a["genes"], "step": .3}, 2, P.sha(a)); ok = {"mean_diff": .01, "lower_bound": .002, "attempt": 1, "reason": "eligible"}
    step = lambda g, adopted, steer, policy, exam: {"generation": g, "adopted": adopted, "steer": steer["id"], "exam": exam, "searches": 1, "policy": policy}
    return {"rows": [{"arm": "recursive", "lineage": 0, "steps": [step(1, True, first, a, ok), step(2, False, a, a, {**ok, "lower_bound": -.01, "reason": "no"}), step(3, True, a, b, {**ok, "attempt": 2}), step(4, False, b, b, None)]},
                     {"arm": "fixed", "lineage": 0, "steps": [step(1, True, first, a, ok), step(2, False, first, a, None)]}]}


def test_a_good_record_passes():
    errors, table = audit.check(good()); assert not errors and [t["steered_by_generation"] for t in table] == [0, 1, 1, 2, 0, 0]


@pytest.mark.parametrize("attack, message", [
    (lambda s: s.pop(1), "out of order"), (lambda s: s.reverse(), "out of order"), (lambda s: s.insert(1, copy.deepcopy(s[0])), "out of order"), (lambda s: s[2].update(steer=P.original()["id"]), "not steered"),
    (lambda s: s[2]["policy"].update(parent_sha256="0" * 64), "wrong parent"), (lambda s: s[2]["policy"].update(generation=5), "wrong parent"), (lambda s: s[1].update(adopted=True), "adopted against"), (lambda s: s[0].update(adopted=False), "changed without"),
    (lambda s: s[0]["exam"].update(mean_diff=-.01), "without a positive"), (lambda s: s[2]["exam"].update(attempt=1), "miscounted"), (lambda s: s[1]["exam"].update(reason="eligible"), "passed but not")])
def test_damage_is_found(attack, message):
    d = good(); attack(d["rows"][0]["steps"]); assert any(message in e for e in audit.check(d)[0])


def test_a_substituted_policy_is_refused():
    d = good(); d["rows"][0]["steps"][2]["policy"]["genes"]["step"] = .9
    with pytest.raises(ValueError, match="bad_policy"): audit.check(d)


def test_search_exam_and_scoring_never_share_a_variant_and_the_cache_adds_nothing(monkeypatch):
    arms = importlib.import_module("recursion_arms"); used, calls = {}, []
    def quality(policy, family, name, split):
        used.setdefault(stage[0], set()).add((family, name)); calls.append((stage[0], policy["id"], family, name)); return (P.vector(policy)[4] + len(name) % 7 / 100) / 2
    def score(solver, family, name, split="develop", shift=False, n=60):
        used.setdefault("fresh", set()).add((family, name)); return .5
    stage = ["?"]; monkeypatch.setattr(arms.Y, "quality", quality); monkeypatch.setattr(arms.Y, "score", score); real_search, real_exam = arms.improve, arms.M.exam
    count = [0]
    def improve(*a):
        count[0] += 1; stage[0] = f"look{count[0]}"; return real_search(*a)
    def exam(*a):
        stage[0] = f"exam{count[0]}"; return real_exam(*a)
    monkeypatch.setattr(arms, "improve", improve); monkeypatch.setattr(arms.M, "exam", exam)
    out = arms.lineage(("t", "recursive", 0, 3)); assert [s["generation"] for s in out["steps"]] == [1, 2, 3]
    monkeypatch.setattr(arms.R, "search", lambda *a, **k: {"best": arms.R.solver_of([0.0] * 16)}); arms.solving(("t", 0, "PACK", False, 0, {"original": P.original()}))
    stages = list(used); assert len([s for s in stages if s.startswith("look")]) == 3 and "fresh" in stages
    for i, a in enumerate(stages):
        for b in stages[i + 1:]: assert not used[a] & used[b], (a, b)
    looks = [c for c in calls if c[0].startswith("look")]; assert len(looks) == len(set(looks))          # a stored value is only the same policy on the same variant
