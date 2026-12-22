"""Autonomous invention engine.

Synthesizes NEW mechanism programs (Python source) from a small typed grammar.
This is "autonomous invention" in the scoped sense: the system composes a program
it was not handed, validates it (AST + sandbox probe), and only then it can be selected.
Human-authored: the grammar templates and the validator. Machine-authored: the composition/params.

Provenance is recorded per candidate.
"""
from __future__ import annotations
import ast, hashlib, random, math
from typing import Dict, Any, List, Tuple

# Grammar: program skeletons with holes. Each produces a pure function:
#   choose_arm(n_arms, budget, pull, rng) -> int
# where pull(i) observes arm i and counts against budget externally.
GRAMMAR = {
    "ucb_variant": r'''
def choose_arm(n_arms, budget, pull, rng):
    pulls = [0]*n_arms; wins = [0.0]*n_arms
    for i in range(min(n_arms, max(1,{warmup}))):
        if sum(pulls) >= budget: break
        o = pull(i); pulls[i]+=1; wins[i]+=o
    while sum(pulls) < budget:
        total = sum(pulls)
        def sc(i):
            if pulls[i]==0: return {prior}
            return wins[i]/pulls[i] + {ucb_c} * math.sqrt(math.log(max(1,total))/pulls[i])
        i = max(range(n_arms), key=sc)
        o = pull(i); pulls[i]+=1; wins[i]+=o
    return max(range(n_arms), key=lambda i: (wins[i]/pulls[i] if pulls[i] else -1, pulls[i]))
''',
    "epsilon_decay": r'''
def choose_arm(n_arms, budget, pull, rng):
    pulls = [0]*n_arms; wins = [0.0]*n_arms
    t = 0
    while sum(pulls) < budget:
        t += 1
        eps = {eps0} / (1.0 + {decay} * t)
        if rng.random() < eps:
            i = rng.randrange(n_arms)
        else:
            i = max(range(n_arms), key=lambda j: (wins[j]/pulls[j] if pulls[j] else {prior}))
        o = pull(i); pulls[i]+=1; wins[i]+=o
    return max(range(n_arms), key=lambda i: (wins[i]/pulls[i] if pulls[i] else -1, pulls[i]))
''',
    "softmax_boltzmann": r'''
def choose_arm(n_arms, budget, pull, rng):
    pulls = [0]*n_arms; wins = [0.0]*n_arms
    tau = {tau}
    while sum(pulls) < budget:
        means = [(wins[i]/pulls[i] if pulls[i] else {prior}) for i in range(n_arms)]
        mx = max(means)
        exps = [math.exp((m-mx)/max(0.01,tau)) for m in means]
        s = sum(exps); probs = [e/s for e in exps]
        r = rng.random(); acc=0.0; i=n_arms-1
        for j,p in enumerate(probs):
            acc += p
            if r <= acc: i=j; break
        o = pull(i); pulls[i]+=1; wins[i]+=o
    return max(range(n_arms), key=lambda i: (wins[i]/pulls[i] if pulls[i] else -1, pulls[i]))
''',
    "successive_reject": r'''
def choose_arm(n_arms, budget, pull, rng):
    pulls = [0]*n_arms; wins = [0.0]*n_arms
    alive = list(range(n_arms))
    rounds = max(1, budget // max(1,n_arms))
    for r in range(rounds):
        for i in list(alive):
            if sum(pulls) >= budget: break
            o = pull(i); pulls[i]+=1; wins[i]+=o
        if len(alive) > 1 and sum(pulls) < budget:
            alive.sort(key=lambda i: (wins[i]/pulls[i] if pulls[i] else -1))
            drop = max(1, len(alive)//{drop_frac_inv})
            alive = alive[drop:]
    if not alive: alive = list(range(n_arms))
    return max(alive, key=lambda i: (wins[i]/pulls[i] if pulls[i] else -1, pulls[i]))
''',
    "ucb_tuned": r'''
def choose_arm(n_arms, budget, pull, rng):
    pulls = [0]*n_arms; wins = [0.0]*n_arms; sq=[0.0]*n_arms
    for i in range(n_arms):
        if sum(pulls) >= budget: break
        o = pull(i); pulls[i]+=1; wins[i]+=o; sq[i]+=o*o
    while sum(pulls) < budget:
        t = sum(pulls)
        def sc(i):
            m = wins[i]/pulls[i]
            v = (sq[i]/pulls[i]) - m*m + math.sqrt(2*math.log(max(2,t))/pulls[i])
            return m + {ucb_c} * math.sqrt(max(0.0,v) * math.log(max(2,t))/pulls[i])
        i = max(range(n_arms), key=sc)
        o = pull(i); pulls[i]+=1; wins[i]+=o; sq[i]+=o*o
    return max(range(n_arms), key=lambda i: (wins[i]/pulls[i] if pulls[i] else -1, pulls[i]))
''',
    "greedy_then_ucb": r'''
def choose_arm(n_arms, budget, pull, rng):
    pulls = [0]*n_arms; wins = [0.0]*n_arms
    explore = min(budget, max(n_arms, {warmup}*n_arms))
    for i in range(n_arms):
        if sum(pulls) >= explore: break
        o = pull(i); pulls[i]+=1; wins[i]+=o
    while sum(pulls) < explore:
        i = rng.randrange(n_arms)
        o = pull(i); pulls[i]+=1; wins[i]+=o
    while sum(pulls) < budget:
        total=sum(pulls)
        i = max(range(n_arms), key=lambda j: (wins[j]/pulls[j] if pulls[j] else 0) + {ucb_c}*math.sqrt(math.log(max(1,total))/max(1,pulls[j])))
        o = pull(i); pulls[i]+=1; wins[i]+=o
    return max(range(n_arms), key=lambda i: (wins[i]/pulls[i] if pulls[i] else -1, pulls[i]))
''',
}

FORBIDDEN = {"import", "__", "open(", "exec(", "eval(", "compile(", "os.", "sys.", "subprocess", "socket", "shutil", "pathlib", "builtins"}

def validate_program(code: str) -> Tuple[bool, str]:
    for bad in FORBIDDEN:
        if bad in code:
            return False, f"forbidden_token:{bad}"
    try:
        tree = ast.parse(code)
    except SyntaxError as e:
        return False, f"syntax:{e.msg}"
    # must define choose_arm
    fnames = {n.name for n in ast.walk(tree) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))}
    if "choose_arm" not in fnames:
        return False, "missing_choose_arm"
    # no imports, no attribute dunders
    for node in ast.walk(tree):
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            return False, "import_not_allowed"
        if isinstance(node, ast.Attribute) and node.attr.startswith("__"):
            return False, "dunder_attr"
        if isinstance(node, ast.Name) and node.id in {"eval","exec","compile","open","__import__"}:
            return False, f"forbidden_name:{node.id}"
    # sandbox probe: run on a toy oracle
    try:
        ns = {"math": math}
        loc = {}
        exec(compile(code, "<probe>", "exec"), ns, loc)  # noqa: S102
        fn = loc["choose_arm"]
        budget = {"n": 0}
        def pull(i): 
            budget["n"] += 1
            if budget["n"] > 20: raise RuntimeError("BUDGET_EXCEEDED")
            return 1.0 if i == 0 else 0.0
        r = fn(n_arms=3, budget=10, pull=pull, rng=random.Random(0))
        if not isinstance(r, int) or not (0 <= r < 3):
            return False, "bad_return"
    except Exception as e:
        return False, f"probe_error:{type(e).__name__}"
    return True, "ok"

def _sample_params(template: str, rng: random.Random) -> Dict[str, Any]:
    return {
        "warmup": rng.randint(1,3),
        "ucb_c": round(rng.uniform(0.2, 2.5), 3),
        "prior": round(rng.uniform(0.2, 0.8), 3),
        "eps0": round(rng.uniform(0.2, 0.9), 3),
        "decay": round(rng.uniform(0.01, 0.5), 3),
        "tau": round(rng.uniform(0.05, 1.5), 3),
        "drop_frac_inv": rng.choice([2,3,4]),
    }

def invent_mechanisms(rng: random.Random, n: int, salt: str = "") -> List[Dict[str,Any]]:
    out = []
    names = list(GRAMMAR.keys())
    for k in range(n * 3):  # over-generate then filter
        if len(out) >= n: break
        name = names[k % len(names)] if k < len(names) else rng.choice(names)
        tmpl = GRAMMAR[name]
        params = _sample_params(name, rng)
        try:
            code = tmpl.format(**params)
        except Exception:
            continue
        ok, reason = validate_program(code)
        cid = "inv_" + hashlib.sha256((code+salt+str(k)).encode()).hexdigest()[:10]
        rec = {
            "id": cid, "kind": "program", "origin": "invention_engine", "template": name,
            "params": params, "code": code, "validated": ok, "validation": reason,
            "provenance": {
                "generator": "invention_engine.v1",
                "grammar_template": name,
                "salt": salt,
                "human_authored": ["grammar_templates","validator","evaluator"],
                "machine_authored": ["template_selection","parameter_sampling","code_instantiation"],
            }
        }
        if ok:
            out.append(rec)
    return out

# ---------------- v2: program mutation / crossover (AST-level) ----------------

def _mutate_numeric_constants(code: str, rng: random.Random) -> str:
    """Mutate numeric constants in a program AST; returns new source or original on failure."""
    try:
        tree = ast.parse(code)
    except SyntaxError:
        return code
    class Mut(ast.NodeTransformer):
        def visit_Constant(self, node):
            if isinstance(node.value, (int, float)) and not isinstance(node.value, bool):
                if rng.random() < 0.35:
                    if isinstance(node.value, int):
                        delta = rng.choice([-1, 1, 2])
                        return ast.copy_location(ast.Constant(value=max(0, node.value + delta)), node)
                    else:
                        factor = rng.uniform(0.7, 1.3)
                        delta = rng.uniform(-0.15, 0.15)
                        nv = node.value * factor + delta
                        # clamp to sane range
                        nv = max(-5.0, min(5.0, nv))
                        return ast.copy_location(ast.Constant(value=round(nv, 4)), node)
            return node
    try:
        mutated = Mut().visit(tree)
        ast.fix_missing_locations(mutated)
        # ast.unparse available in py3.9+
        return ast.unparse(mutated)
    except Exception:
        return code


def _crossover_programs(code_a: str, code_b: str, rng: random.Random) -> str:
    """Simple structural crossover: swap a function-body statement block when possible."""
    try:
        ta, tb = ast.parse(code_a), ast.parse(code_b)
        fa = [n for n in ta.body if isinstance(n, ast.FunctionDef) and n.name == "choose_arm"]
        fb = [n for n in tb.body if isinstance(n, ast.FunctionDef) and n.name == "choose_arm"]
        if not fa or not fb:
            return code_a
        ba, bb = list(fa[0].body), list(fb[0].body)
        if len(ba) < 3 or len(bb) < 3:
            return code_a
        # swap a middle slice
        i = rng.randrange(1, len(ba)-1)
        j = rng.randrange(1, len(bb)-1)
        new_body = ba[:i] + bb[j:j+1] + ba[i+1:]
        fa[0].body = new_body
        ast.fix_missing_locations(ta)
        return ast.unparse(ta)
    except Exception:
        return code_a


def mutate_program(parent: Dict[str, Any], rng: random.Random, salt: str = "") -> Dict[str, Any] | None:
    """Mutate an existing validated program mechanism to produce a new candidate."""
    code = parent.get("code")
    if not code:
        return None
    new_code = _mutate_numeric_constants(code, rng)
    if new_code.strip() == code.strip():
        # force a small change
        new_code = _mutate_numeric_constants(code, rng)
    ok, reason = validate_program(new_code)
    if not ok:
        return None
    cid = "inv_mut_" + hashlib.sha256((new_code + salt + str(rng.random())).encode()).hexdigest()[:10]
    return {
        "id": cid, "kind": "program", "origin": "invention_mutation", "template": parent.get("template", "mutated"),
        "params": {"mutated_from": parent.get("id")}, "code": new_code, "validated": ok, "validation": reason,
        "provenance": {
            "generator": "invention_engine.v2_mutation",
            "parent_id": parent.get("id"),
            "salt": salt,
            "human_authored": ["grammar_templates", "validator", "evaluator", "mutation_operator"],
            "machine_authored": ["ast_constant_mutation", "selection_of_parent"],
        },
    }


def crossover_programs(parent_a: Dict[str, Any], parent_b: Dict[str, Any], rng: random.Random, salt: str = "") -> Dict[str, Any] | None:
    ca, cb = parent_a.get("code"), parent_b.get("code")
    if not ca or not cb:
        return None
    new_code = _crossover_programs(ca, cb, rng)
    ok, reason = validate_program(new_code)
    if not ok:
        # try reverse
        new_code = _crossover_programs(cb, ca, rng)
        ok, reason = validate_program(new_code)
    if not ok:
        return None
    cid = "inv_xo_" + hashlib.sha256((new_code + salt + str(rng.random())).encode()).hexdigest()[:10]
    return {
        "id": cid, "kind": "program", "origin": "invention_crossover", "template": "crossover",
        "params": {"parents": [parent_a.get("id"), parent_b.get("id")]}, "code": new_code, "validated": ok, "validation": reason,
        "provenance": {
            "generator": "invention_engine.v2_crossover",
            "parents": [parent_a.get("id"), parent_b.get("id")],
            "salt": salt,
            "human_authored": ["grammar_templates", "validator", "evaluator", "crossover_operator"],
            "machine_authored": ["ast_statement_crossover", "parent_selection"],
        },
    }


def invent_mechanisms_v2(rng: random.Random, n: int, salt: str = "", archive: List[Dict[str, Any]] = None) -> List[Dict[str, Any]]:
    """v2: mix template invention with mutation/crossover from an elite archive."""
    archive = [a for a in (archive or []) if a and a.get("kind") == "program" and a.get("code")]
    out: List[Dict[str, Any]] = []
    # reserve slots: half template, rest mutation/crossover when archive available
    n_template = max(1, n - max(1, n // 2)) if archive else n
    n_mut = n - n_template
    out.extend(invent_mechanisms(rng, n_template, salt=salt))
    attempts = 0
    while len(out) < n and attempts < n * 6:
        attempts += 1
        if not archive:
            break
        parent = rng.choice(archive)
        if rng.random() < 0.35 and len(archive) > 1:
            other = rng.choice(archive)
            cand = crossover_programs(parent, other, rng, salt=salt)
        else:
            cand = mutate_program(parent, rng, salt=salt)
        if cand and cand.get("validated"):
            out.append(cand)
    # fill remainder from templates if mutation failed
    if len(out) < n:
        out.extend(invent_mechanisms(rng, n - len(out), salt=salt + "_fill"))
    # dedupe by code hash
    seen = set(); uniq = []
    for c in out:
        h = hashlib.sha256((c.get("code") or c.get("id"," ")).encode()).hexdigest()
        if h in seen: continue
        seen.add(h); uniq.append(c)
    return uniq[:n]
