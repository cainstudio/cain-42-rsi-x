"""Many lineages: separate, resumable, tamper-evident, and exploring never becomes confirming by itself."""
import json, multiprocessing, random
import pytest
from improver.meta_improver import learn as L, lineages as M, policy as P, yields as Y

SMALL = L.Style(stages=((4, 3), (2, 3)))


@pytest.fixture(autouse=True)
def small(monkeypatch):
    """Small races and an exam of 3 variants per family: the bookkeeping is under test, not the science."""
    monkeypatch.setattr(M, "STYLES", {k: (L.Style(**{**v[0].__dict__, "stages": SMALL.stages}), v[1]) for k, v in M.STYLES.items()})
    monkeypatch.setattr(M, "GATE_V4", {**M.GATE_V4, "tasks_per_domain": 3}); monkeypatch.setattr(M, "EXAM", 18)
    monkeypatch.setattr(M, "exam", lambda new, old, salt, attempt: {"eligible": int(salt[-1]) % 2 == 0, "mean_diff": .01, "attempt": attempt, "reason": "test"})
    monkeypatch.setattr(Y, "quality", lambda p, family, name, split: .5 + p["genes"]["batch"] / 4 + random.Random(f"{p['id']}{family}{name}").random() / 50)


def plan(name="explore-t", arms=("full", "random"), n=2, budget=160, **kw):
    return M.manifest(name, list(arms), n, budget, **kw)


def run(folder, p, only=None):
    M.open_campaign(folder, p)
    for row in p["lineages"][:only]:
        M.lineage((str(folder), p, row))
    return M.load(folder)[1]


def test_lineages_are_independent_and_repeatable(tmp_path):
    p = plan(); a, b = run(tmp_path / "a", p), run(tmp_path / "b", p)
    assert a == b and len({r[-1]["sha256"] for r in a.values()}) == 4
    alone = tmp_path / "c"; M.open_campaign(alone, p); M.lineage((str(alone), p, p["lineages"][3]))       # another order, other lineages missing
    assert M.load(alone)[1][p["lineages"][3]["id"]] == a[p["lineages"][3]["id"]]


def test_an_interrupted_lineage_continues_with_the_same_result(tmp_path):
    p = plan(); whole = run(tmp_path / "a", p, 1); row = p["lineages"][0]
    path = M.record_path(tmp_path / "a", row["id"]); text = path.read_text(); lines = text.splitlines(True); assert len(lines) > 3
    path.write_text("".join(lines[:2]) + lines[2][:50])         # killed while writing generation 3
    M.lineage((str(tmp_path / "a"), p, row)); assert path.read_text() == text
    M.lineage((str(tmp_path / "a"), p, row)); assert path.read_text() == text    # finished: nothing is added
    assert whole[row["id"]] == M.load(tmp_path / "a")[1][row["id"]]


@pytest.mark.parametrize("edit, error", [
    (lambda r: r.update(spent=0), "altered_record"), (lambda r: r["policy"]["genes"].update(step=.5), "altered_record"), (lambda r: r.update(adopted=not r["adopted"]), "altered_record")])
def test_altered_records_are_found(tmp_path, edit, error):
    p = plan(); run(tmp_path, p, 1); path = M.record_path(tmp_path, p["lineages"][0]["id"]); lines = path.read_text().splitlines(True)
    r = json.loads(lines[1]); edit(r); path.write_text(lines[0] + M.canon(r) + "\n" + "".join(lines[2:]))
    with pytest.raises(ValueError, match=error):
        M.load(tmp_path)


def test_a_rewritten_chain_with_a_false_parent_is_found(tmp_path):
    p = plan(); rs = run(tmp_path, p, 1)[p["lineages"][0]["id"]]; at = next(i for i, r in enumerate(rs) if r["adopted"]); before, out = rs[at]["before"], []
    for r in rs[at:]:
        body = {k: v for k, v in r.items() if k != "sha256"}; body["before"] = before
        if r["generation"] == at + 1:
            body["candidate"] = body["policy"] = {**body["policy"], "parent_sha256": "0" * 64}
        before = M.digest(body); out.append(M.canon({**body, "sha256": before}) + "\n")
    path = M.record_path(tmp_path, p["lineages"][0]["id"]); path.write_text("".join(path.read_text().splitlines(True)[:at] + out))
    with pytest.raises(ValueError, match="broken_ancestry"):
        M.load(tmp_path)


def test_missing_swapped_and_foreign_records_are_found(tmp_path):
    p = plan(); run(tmp_path, p); a, b = (M.record_path(tmp_path, r["id"]) for r in p["lineages"][:2]); text = a.read_text()
    a.write_text("".join(text.splitlines(True)[1:]))
    with pytest.raises(ValueError): M.load(tmp_path)
    a.write_text(b.read_text())                                  # the record of another lineage
    with pytest.raises(ValueError): M.load(tmp_path)
    a.write_text(text); (tmp_path / "lineages/extra.jsonl").write_text("")
    with pytest.raises(ValueError, match="unknown_lineage"): M.load(tmp_path)


def test_the_configuration_cannot_change_after_the_start(tmp_path):
    M.open_campaign(tmp_path, plan())
    M.open_campaign(tmp_path, plan())
    with pytest.raises(ValueError, match="another_configuration"): M.open_campaign(tmp_path, plan(budget=999))
    m = json.loads((tmp_path / "manifest.json").read_text()); m["budget_searches"] = 10 ** 6; (tmp_path / "manifest.json").write_text(json.dumps(m))
    with pytest.raises(ValueError, match="altered_manifest"): M.load(tmp_path)


def test_duplicate_lineages_are_refused(tmp_path):
    p = plan(); p["lineages"].append(p["lineages"][0])
    with pytest.raises(ValueError, match="duplicate"): M.open_campaign(tmp_path, p)
    with pytest.raises(ValueError, match="bad_arms"): plan(arms=("full", "full"))


@pytest.mark.parametrize("name, prereg", [("t", None), ("confirm-t", None), ("explore-t", "ab" * 32), ("explore-../x", None), ("confirm_1", "ab" * 32)])
def test_exploring_and_confirming_keep_separate_names(name, prereg):
    with pytest.raises(ValueError):
        plan(name, preregistration=prereg)


def _hold(folder, row, ready, stop):
    import fcntl
    with open(M.record_path(folder, row["id"]).with_suffix(".lock"), "w") as f:
        fcntl.flock(f, fcntl.LOCK_EX); ready.set(); stop.wait(20)


def test_one_lineage_cannot_run_twice_at_the_same_time(tmp_path):
    p = plan(); M.open_campaign(tmp_path, p); ctx = multiprocessing.get_context("fork"); ready, stop = ctx.Event(), ctx.Event()
    other = ctx.Process(target=_hold, args=(tmp_path, p["lineages"][0], ready, stop)); other.start(); ready.wait(20)
    with pytest.raises(RuntimeError, match="already_running"): M.lineage((str(tmp_path), p, p["lineages"][0]))
    stop.set(); other.join()


def test_every_arm_stays_within_the_same_budget(tmp_path):
    p = plan(arms=tuple(M.STYLES), n=1); assert all(0 < rs[-1]["spent"] <= 160 for rs in run(tmp_path, p).values())


def test_a_transfer_is_recorded_with_its_source(tmp_path):
    donor = P.make({**P.original()["genes"], "batch": 1.0}, 3, "a" * 64)
    p = plan("explore-x", ("transfer", "full"), 1, donors={"0": [["explore-t/full/1", donor]]}); records = run(tmp_path, p)
    kinds = [r["facts"]["first_look_by_kind"] for r in records["explore-x/transfer/0"]]
    assert any("transfer" in k for k in kinds) and not any("transfer" in r["facts"]["first_look_by_kind"] for r in records["explore-x/full/0"])
    assert all(set(r["knowledge"]["kinds"]) == set(L.KINDS) for r in records["explore-x/transfer/0"])
    with pytest.raises(ValueError): plan(arms=("transfer",))


def test_the_registry_refuses_shortcuts():
    e = M.discovery(P.original(), "explore-t/full/0", [])
    with pytest.raises(ValueError): M.advance(e, "confirmatory_testing_completed", "confirm-1")
    e = M.advance(M.advance(M.advance(e, "under_investigation", "x"), "promising", "x"), "eligible_for_preregistration", "x")
    with pytest.raises(ValueError, match="do_not_confirm"): M.advance(e, "confirmatory_testing_completed", "explore-t")
    done = M.advance(e, "confirmatory_testing_completed", "confirm-1")
    with pytest.raises(PermissionError): M.advance(done, "independently_replicated", "me")
    with pytest.raises(ValueError): M.discovery(P.original(), "confirm-1/full/0", [])


# ---- choosing the kind of change: the defect of the trial run was that a copy with sorted keys changed the choice

def shuffled(k, seed):
    r = random.Random(seed); mix = lambda d: dict(r.sample(list(d.items()), len(d)))
    return mix({**k, "kinds": mix(k["kinds"]), "genes": mix(k["genes"])})


def used():
    k = L.empty(); r = random.Random(4)
    k["kinds"] = {n: [r.randint(1, 30), r.random() / 50] for n in L.KINDS}; k["genes"] = {g: [r.random() * 9, r.gauss(0, .01), r.gauss(0, .01)] for g in P.GENES}
    k["worked"], k["failed"] = [[.1] * len(P.GENES)], [[-.1] * len(P.GENES)]
    return k


def test_the_order_of_keys_does_not_matter():
    k = used(); make = lambda k: [L.child(P.original(), k, random.Random(s))[0]["id"] for s in range(200)]
    assert all(make(shuffled(k, s)) == make(k) for s in range(5)) and make(json.loads(json.dumps(k, sort_keys=True))) == make(k)


def test_probabilities_are_proper_and_unusable_kinds_get_none():
    for k in (L.empty(), used(), {**used(), "worked": []}, {**used(), "failed": []}):
        p = dict(zip(L.KINDS, L.chances(k))); assert abs(sum(p.values()) - 1) < 1e-12 and min(p.values()) >= 0
        assert (p["onward"] > 0) == bool(k["worked"]) and (p["away"] > 0) == bool(k["failed"])
    assert L.chances(L.empty())[L.KINDS.index("trend")] == 0
    with pytest.raises(ValueError, match="no_usable_kind"): L.chances(L.empty(), ("onward",))
    big = used(); big["kinds"]["few"] = [10 ** 6, 9e8]; assert abs(sum(L.chances(big)) - 1) < 1e-12


def test_experience_changes_later_choices():
    k = L.empty(); k["kinds"]["many"] = [40, .4]; k["kinds"]["few"] = [40, 0.0]
    assert L.chances(k)[1] > 3 * L.chances(k)[0] and L.chances(L.empty())[0] == L.chances(L.empty())[1]


@pytest.mark.parametrize("bad", [float("nan"), float("inf"), "1", None, True, 1e12])
def test_invalid_numbers_are_refused(bad):
    k = used(); k["kinds"]["few"][1] = bad
    with pytest.raises(ValueError, match="bad_meta_knowledge"): L.check(k)


@pytest.mark.parametrize("bad", [float("nan"), float("inf"), -1.0, 2.0, None])
def test_invalid_scores_are_refused(bad):
    with pytest.raises(ValueError, match="invalid_quality"):
        L.generation(P.original(), L.empty(), lambda n: list(range(n)), lambda jobs: [bad] * len(jobs), random.Random(1), SMALL)
