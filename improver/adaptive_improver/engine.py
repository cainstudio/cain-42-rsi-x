"""Score-informed search: each batch of proposals depends on the measured outcomes of the earlier ones.

    knowledge -> choose a kind of change and the features to change -> propose -> measure against the current best on the
    same tasks -> update knowledge -> next batch

Candidates are compared task by task on shared tasks. What is learned is taken from those differences only: names, ids,
order and task contents are not inputs. The search sees development tasks; the exam is drawn later by the ledger.
"""
from __future__ import annotations
import math, statistics
from . import state as S
from .families import D, SOLVER_KIND

LEARNERS = ("adaptive", "frozen", "random")
PRIOR = 3.0   # pseudo-observations at the average, so one lucky look does not decide


def solver_of(weights) -> dict:
    w = [round(float(x), 6) + 0.0 for x in weights]
    return {"id": "w_" + S.sha(w)[:12], "kind": "param", "solver": SOLVER_KIND, "weights": w}


def _importance(k: S.Knowledge):
    """Per feature: average absolute effect of changing it, pulled to the overall average while little is known."""
    e = k.effectiveness
    seen = sum(e.feature_seen)
    average = sum(e.feature_effect) / seen if seen else 1.0
    return [(x + PRIOR * average) / (n + PRIOR) for x, n in zip(e.feature_effect, e.feature_seen)]


def feature_weights(k: S.Knowledge):
    """Chance of changing each feature: optimistic importance (more for uncertain ones), with a fixed exploring share."""
    e, u, value = k.effectiveness, k.uncertainty, _importance(k)
    top = []
    for i, v in enumerate(value):
        n = e.feature_seen[i]
        spread = math.sqrt(max(u.feature_square[i] / n - (e.feature_effect[i] / n) ** 2, 0.0)) if n > 1 else v
        top.append(max(v + spread / math.sqrt(n + PRIOR), 1e-9) ** 2)
    total = sum(top)
    return [k.policy.explore / D + (1 - k.policy.explore) * t / total for t in top]


def operator_weights(k: S.Knowledge):
    e = k.effectiveness
    average = sum(e.gained) / sum(e.tried) if sum(e.tried) else 1.0
    raw = [(g + PRIOR * average) / (n + PRIOR) for g, n in zip(e.gained, e.tried)]
    total = sum(raw)
    if total <= 0:
        return [1 / len(raw)] * len(raw)
    return [k.policy.explore / len(raw) + (1 - k.policy.explore) * x / total for x in raw]


def _pick(rng, weights, count):
    pool, out = list(range(len(weights))), []
    for _ in range(count):
        i = rng.choices(pool, [weights[j] for j in pool])[0]
        pool.remove(i); out.append(i)
    return out


def propose(k: S.Knowledge, best, second, rng, learner="adaptive"):
    """(weights, operator index, step per feature). Uses nothing but the knowledge, two solvers and the random stream."""
    if learner == "random":
        w = [rng.gauss(0, 1) for _ in range(D)]
        return w, None, None
    even = learner == "frozen"
    op = rng.choices(range(len(S.OPERATORS)), [1] * len(S.OPERATORS) if even else operator_weights(k))[0]
    if S.OPERATORS[op] == "blend" and second is None:
        op = S.OPERATORS.index("few")
    w = list(best)
    if S.OPERATORS[op] == "blend":
        share = rng.uniform(.25, 1.25)
        w = [b + share * (s - b) for b, s in zip(best, second)]
    else:
        size = {"one": 1, "few": 3, "many": D // 2}[S.OPERATORS[op]]
        for i in _pick(rng, [1] * D if even else feature_weights(k), size):
            w[i] += rng.gauss(0, k.policy.step)
    return w, op, [a - b for a, b in zip(w, best)]


def _learn(k: S.Knowledge, seen):
    """seen: [(operator, step, mean difference to the parent on shared tasks, squared error of that mean)]."""
    e, u = k.effectiveness, k.uncertainty
    tried, gained = list(e.tried), list(e.gained)
    count, effect, square = list(e.feature_seen), list(e.feature_effect), list(u.feature_square)
    for op, step, diff, _ in seen:
        tried[op] += 1; gained[op] += max(diff, 0.0)
        size = sum(x * x for x in step)
        for i, x in enumerate(step):
            if x and size and S.OPERATORS[op] != "blend":
                share = x * x / size                     # credit in proportion to the part this feature had in the change
                count[i] += share; effect[i] += share * abs(diff); square[i] += share * diff * diff
    return S.Knowledge(k.strategy, k.policy, S.OperatorEffectiveness(tuple(tried), tuple(gained), tuple(count), tuple(effect)),
                       S.Uncertainty(tuple(square), u.noise_sum + sum(s[3] for s in seen), u.noise_count + len(seen)),
                       S.SearchExperience(k.experience.generations, k.experience.candidates + len(seen)), k.allocation)


def discounted(k: S.Knowledge) -> S.Knowledge:
    """Inherited knowledge counts for at most `trust` observations, so what is seen now can overrule it."""
    e, u = k.effectiveness, k.uncertainty
    f = min(1.0, k.policy.trust / max(sum(e.tried), 1e-9))
    cut = lambda xs: tuple(x * f for x in xs)
    return S.Knowledge(k.strategy, k.policy, S.OperatorEffectiveness(cut(e.tried), cut(e.gained), cut(e.feature_seen), cut(e.feature_effect)),
                       S.Uncertainty(cut(u.feature_square), u.noise_sum * f, u.noise_count * f), k.experience, k.allocation)


def search(start, tasks, rng, measure, knowledge=None, learner="adaptive"):
    """Find a better solver within the budget. `measure(solver, tasks) -> [quality]` is the caller's governed evaluator.

    `tasks(n)` returns the next n fresh development tasks. Returns the best solver found, the new knowledge, the
    provenance of every proposal and the evaluation history. Adopts nothing.
    """
    if learner not in LEARNERS:
        raise ValueError("unknown_learner")
    k = discounted(knowledge or S.Knowledge())
    plan, runs = k.allocation, 0
    best, second, origin, history, trail = list(start["weights"]), None, S.sha(list(start["weights"])), [], []
    # one batch: everyone and the current best on the first tasks, the two leaders and the best on the second tasks
    price = (plan.batch + 1) * plan.first_look + 3 * plan.second_look
    for batch in range(plan.total // price):
        first, more = tasks(plan.first_look), tasks(plan.second_look)
        base = measure(solver_of(best), first); field, seen = [], []
        runs += len(first)
        for _ in range(plan.batch):
            w, op, step = propose(k, best, second, rng, learner)
            cand = solver_of(w)
            scores = measure(cand, first); runs += len(first)
            diffs = [a - b for a, b in zip(scores, base)]
            mean = statistics.fmean(diffs)
            field.append((mean, len(field), cand, diffs))
            trail.append(S.CandidateProvenance(S.sha(cand["weights"]), S.sha(list(best)), S.OPERATORS[op] if op is not None else "random", k.sha256, batch))
            history.append((S.sha(cand["weights"]), len(first), mean))
            if op is not None:
                seen.append((op, step, mean, statistics.variance(diffs) / len(diffs)))
        field.sort(key=lambda x: (-x[0], x[1]))
        base2 = measure(solver_of(best), more); runs += len(more)
        finals = []
        for _, _, cand, diffs in field[:2]:
            diffs = diffs + [a - b for a, b in zip(measure(cand, more), base2)]
            runs += len(more)
            mean, error = statistics.fmean(diffs), statistics.stdev(diffs) / math.sqrt(len(diffs))
            finals.append((mean - 0.5 * error, mean, cand))   # a noisy gain counts for less than a steady one
            history.append((S.sha(cand["weights"]), len(diffs), mean))
        finals.sort(key=lambda x: -x[0])
        if learner == "adaptive":
            k = _learn(k, seen)
        if finals[0][0] > 0:
            second, best = best, list(finals[0][2]["weights"])
        elif finals[0][1] > -0.02:
            second = list(finals[0][2]["weights"])
    if runs > plan.total:
        raise RuntimeError("discovery_budget_exceeded")
    k = S.Knowledge(k.strategy, k.policy, k.effectiveness, k.uncertainty,
                    S.SearchExperience(k.experience.generations + 1, k.experience.candidates), k.allocation)
    return {"best": solver_of(best) if S.sha(best) != origin else start, "knowledge": k if learner == "adaptive" else (knowledge or S.Knowledge()),
            "provenance": trail, "history": S.EvaluationHistory(tuple(history)), "task_runs": runs}
