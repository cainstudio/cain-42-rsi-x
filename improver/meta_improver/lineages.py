"""Many independent lineages of search policies: identity, records, recovery, registry, and the gate from exploring to confirming.

A campaign is a folder: `manifest.json` (fixed before the first search), one append-only, hash-chained record per lineage in
`lineages/`, and what `summary` and `registry` derive from them. Nothing here adopts into the governed loop.
"""
from __future__ import annotations
import hashlib, json, os, re, statistics, time
from pathlib import Path
from improver.adaptive_improver.families import FAMILIES, rng_of
from improver.improvement_engine.gate import GATE_V4, gate_hash, paired_gate
from . import learn as L, policy as P, yields as Y

STYLES = {
    "full": (L.Style(), "all kinds of change, with knowledge from earlier generations"),
    "forget": (L.Style(carry=False), "the same without memory: knowledge is emptied before every generation"),
    "failures": (L.Style(kinds=("few", "many", "away")), "learns only from changes that lost"),
    "exploit": (L.Style(kinds=("few", "trend", "onward"), width=.7), "small steps along what has worked"),
    "explore": (L.Style(kinds=("few", "many"), width=2.0), "large blind steps"),
    "careful": (L.Style(stages=((12, 24), (6, 36), (3, 60))), "fewer children, each measured longer, because of uncertainty"),
    "thrifty": (L.Style(stages=((16, 6), (5, 15), (2, 30))), "cheap generations, therefore more of them"),
    "diverse": (L.Style(archive=3), "good policies that were not adopted have children too"),
    "random": (L.Style(random=True), "control: policies drawn at random, the same races"),
}
EXAM = 2 * len(FAMILIES) * GATE_V4["tasks_per_domain"]
NAMES = re.compile(r"(explore|confirm)-[a-z0-9]{1,24}")
STATES = ("discovered", "under_investigation", "rejected", "promising", "eligible_for_preregistration", "confirmatory_testing_completed", "independently_replicated")
canon = lambda x: json.dumps(x, sort_keys=True, separators=(",", ":"), allow_nan=False)
digest = lambda x: hashlib.sha256(canon(x).encode()).hexdigest()


def manifest(name, arms, lineages, budget, donors=None, preregistration=None):
    """arms: styles; `budget`: searches per lineage, the same for all. donors: {lineage number: [[source id, policy]]}."""
    if not NAMES.fullmatch(name):
        raise ValueError("campaign_name_must_begin_with_explore_or_confirm")
    if name.startswith("confirm-") != bool(preregistration):
        raise ValueError("only_and_every_confirmation_needs_a_preregistration")
    if len(set(arms)) != len(arms) or not set(arms) <= {*STYLES, "transfer"} or ("transfer" in arms) != bool(donors):
        raise ValueError("bad_arms")
    rows = [{"id": f"{name}/{arm}/{i}", "arm": arm, "number": i} for i in range(lineages) for arm in arms]
    return {"schema": "rsix.campaign.v1", "name": name, "budget_searches": budget, "runs_per_search": P.RUNS, "lineages": rows,
            "styles": {a: {"hypothesis": STYLES[a][1], "stages": STYLES[a][0].stages} for a in arms if a in STYLES}, "gate_sha256": gate_hash(GATE_V4),
            "original_policy_sha256": P.sha(P.original()), "donors": donors, "preregistration_sha256": preregistration}


def open_campaign(folder, plan):
    """Create the campaign, or continue it only if it is the same one."""
    folder = Path(folder); ids = [x["id"] for x in plan["lineages"]]
    if len(set(ids)) != len(ids):
        raise ValueError("duplicate_lineage")
    path, text = folder / "manifest.json", json.dumps({**plan, "sha256": digest(plan)}, indent=1) + "\n"
    (folder / "lineages").mkdir(parents=True, exist_ok=True)
    try:
        with open(path, "x") as f:
            f.write(text)
    except FileExistsError:
        if json.loads(path.read_text()) != json.loads(text):
            raise ValueError("campaign_exists_with_another_configuration") from None


def record_path(folder, lineage_id):
    return Path(folder) / "lineages" / (lineage_id.replace("/", "_") + ".jsonl")


def read_records(folder, plan, row):
    """All generations of one lineage. A half-written last line (a crash) is dropped; any other damage is an error."""
    path = record_path(folder, row["id"]); out, before = [], digest([digest(plan), row])
    lines = path.read_text().split("\n") if path.exists() else [""]
    for i, line in enumerate(lines[:-1]):
        try:
            r = json.loads(line)
        except ValueError as exc:
            raise ValueError(f"damaged_record:{row['id']}:{i}") from exc
        body = {k: v for k, v in r.items() if k != "sha256"}
        if r.get("sha256") != digest(body) or body["before"] != before or body["generation"] != i + 1:
            raise ValueError(f"altered_record:{row['id']}:{i}")
        if body["adopted"] and (body["policy"] != body["candidate"] or P.check(body["policy"])["parent_sha256"] != (P.sha(out[-1]["policy"]) if out else P.sha(P.original()))):
            raise ValueError(f"broken_ancestry:{row['id']}:{i}")
        out.append(r); before = r["sha256"]
    return out, before, len("\n".join(lines[:-1])) + (len(lines) > 1)


def exam(new, old, salt, attempt):
    rows = lambda p: [{"uid": t.uid, "domain": t.domain, "quality": Y.quality(p, t.domain, t.name, t.split)} for t in Y.suite(salt, "exam", GATE_V4["tasks_per_domain"])]
    return paired_gate(rows(new), rows(old), GATE_V4, attempt)


def lineage(job):
    """Run or continue one lineage until the next generation would not fit in the budget. All state is rebuilt from its record."""
    folder, plan, row = job
    style = STYLES["full" if row["arm"] == "transfer" else row["arm"]][0]; name, number = plan["name"], row["number"]
    donors = [(s, P.check(p)) for s, p in (plan["donors"] or {}).get(str(number), [])] if row["arm"] == "transfer" else []
    path = record_path(folder, row["id"]); lock = path.with_suffix(".lock")
    with open(lock, "w") as held:
        import fcntl
        try:
            fcntl.flock(held, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise RuntimeError(f"lineage_already_running:{row['id']}") from None
        records, before, good = read_records(folder, plan, row)
        if path.exists() and path.stat().st_size != good:
            os.truncate(path, good)
        while True:
            last = records[-1] if records else None
            policy, k = (last["policy"], last["knowledge"]) if last else (P.original(), L.empty())
            spent, g = last["spent"] if last else 0, len(records) + 1
            if spent + L.cost(style) + EXAM > plan["budget_searches"]:
                return {"id": row["id"], "generations": len(records), "spent": spent}
            attempts = 0
            for r in reversed(records):
                if r["adopted"]:
                    break
                attempts += r["exam"] is not None
            began, salt, asked = time.time(), f"{name}/{number}/g{g}", [0]        # arms with the same number meet the same variants
            def variants(n):
                asked[0] += 1
                return Y.suite(f"{salt}|meta{asked[0]}", "dev", n // len(FAMILIES))
            def yields(jobs):
                return [Y.quality(p, t.domain, t.name, t.split) for p, t in jobs]
            out = L.generation(policy, k if style.carry else L.empty(), variants, yields, rng_of(name, number, "children", g), style,
                               last["archive"][:style.archive] if last else (), donors)
            gate = exam(out["candidate"], policy, salt, attempts + 1) if out["candidate"] else None
            adopted = bool(gate and gate["eligible"])
            body = {"lineage": row["id"], "generation": g, "before": before, "adopted": adopted, "candidate": out["candidate"], "policy": out["candidate"] if adopted else policy,
                    "knowledge": L.after_decision(out["knowledge"], adopted), "archive": out["archive"] if style.archive else [], "facts": out["facts"],
                    "exam": gate and {x: gate[x] for x in ("mean_diff", "lower_bound", "se", "domain_diffs", "attempt", "reason") if x in gate},
                    "spent": spent + out["searches"] + (EXAM if gate else 0)}
            r = {**body, "sha256": digest(body)}
            with open(path, "a") as f:
                f.write(canon(r) + "\n"); f.flush(); os.fsync(f.fileno())
            records.append(json.loads(canon(r))); before = r["sha256"]; Y.cached.cache_clear()
            print(f"{row['id']} g{g} {'adopted' if adopted else 'kept'} {gate['mean_diff'] if gate else 0:+.4f} {time.time() - began:.0f}s", flush=True)


def load(folder):
    folder = Path(folder); plan = json.loads((folder / "manifest.json").read_text()); given = plan.pop("sha256")
    if digest(plan) != given:
        raise ValueError("altered_manifest")
    known = {record_path(folder, r["id"]).name for r in plan["lineages"]}
    if {p.name for p in (folder / "lineages").glob("*.jsonl")} - known:
        raise ValueError("unknown_lineage_record")
    return plan, {r["id"]: read_records(folder, plan, r)[0] for r in plan["lineages"]}


def summary(plan, records):
    """Per lineage: adoptions, spent compute, sum of exam gains, stagnation. Exam gains of adopted policies are a little too good (chosen)."""
    out = []
    for row in plan["lineages"]:
        rs = records[row["id"]]; won = [r["exam"]["mean_diff"] for r in rs if r["adopted"]]
        since = next((i for i, r in enumerate(reversed(rs)) if r["adopted"]), len(rs))
        out.append({"id": row["id"], "arm": row["arm"], "generations": len(rs), "exams": sum(r["exam"] is not None for r in rs), "adoptions": len(won), "refused_by_exam": sum(r["exam"] is not None and not r["adopted"] for r in rs),
                    "exam_gain_sum": round(sum(won), 6), "searches": rs[-1]["spent"] if rs else 0, "generations_since_adoption": since, "stagnated": since >= 3,
                    "searches_per_adoption": round(rs[-1]["spent"] / len(won)) if won else None, "policy": rs[-1]["policy"]["id"] if rs else None})
    return out


def advance(entry, state, evidence):
    """Move a discovery to another state. Skipping steps, and calling something replicated, are refused."""
    allowed = {"discovered": ("under_investigation", "rejected"), "under_investigation": ("promising", "rejected"), "promising": ("eligible_for_preregistration", "rejected"),
               "eligible_for_preregistration": ("confirmatory_testing_completed", "rejected")}
    if state not in STATES:
        raise ValueError("unknown_state")
    if state == "independently_replicated":
        raise PermissionError("only_an_outside_party_can_replicate")
    if state not in allowed.get(entry["state"], ()):
        raise ValueError(f"step_not_allowed:{entry['state']}->{state}")
    if not isinstance(evidence, str) or not evidence:
        raise ValueError("evidence_needed")
    if state == "confirmatory_testing_completed" and not evidence.startswith("confirm-"):
        raise ValueError("exploratory_results_do_not_confirm")
    return {**entry, "state": state, "steps": [*entry["steps"], {"state": state, "evidence": evidence}]}


def discovery(policy, lineage_id, ancestry):
    if not lineage_id.startswith("explore-"):
        raise ValueError("discoveries_come_from_exploring")
    return {"policy_sha256": P.sha(P.check(policy)), "policy": policy, "lineage": lineage_id, "ancestry": list(ancestry), "state": "discovered", "steps": [{"state": "discovered", "evidence": lineage_id}]}
