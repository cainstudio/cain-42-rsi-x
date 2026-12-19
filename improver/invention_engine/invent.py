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

def _mutate_program(code: str, rng: random.Random) -> str:
    """Bounded AST numeric mutation over an existing validated program (machine-applied, bounded)."""
    try:
        tree = ast.parse(code)
    except SyntaxError:
        return code
    nums = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)) and not isinstance(node.value, bool):
            nums.append(node)
    if not nums:
        return code
    node = rng.choice(nums)
    v = node.value
    if isinstance(v, int):
        delta = rng.choice([-2, -1, 1, 2])
        node.value = int(max(0, v + delta))
    else:
        factor = rng.choice([0.5, 0.8, 1.25, 1.5])
        node.value = float(max(0.0001, v * factor))
    try:
        return ast.unparse(tree) + "\n"
    except Exception:
        return code


def invent_mechanisms(rng: random.Random, n: int, salt: str = "", archive: List[Dict[str, Any]] = None) -> List[Dict[str, Any]]:
    out = []
    names = list(GRAMMAR.keys())
    archive = [a for a in (archive or []) if a.get('kind') == 'program' and a.get('code') and a.get('validated', True)]
    for k in range(n * 4):  # over-generate then filter
        if len(out) >= n:
            break
        mode = 'template'
        if archive and rng.random() < 0.35:
            mode = 'mutate_archive'
        if mode == 'mutate_archive':
            parent = rng.choice(archive)
            code = _mutate_program(parent['code'], rng)
            name = parent.get('template', 'mutated_program')
            params = {'mutated_from': parent.get('id')}
        else:
            name = names[k % len(names)] if k < len(names) else rng.choice(names)
            tmpl = GRAMMAR[name]
            params = _sample_params(name, rng)
            try:
                code = tmpl.format(**params)
            except Exception:
                continue
        ok, reason = validate_program(code)
        cid = "inv_" + hashlib.sha256((code + salt + str(k) + mode).encode()).hexdigest()[:10]
        rec = {
            "id": cid, "kind": "program", "origin": "invention_engine", "template": name,
            "params": params, "code": code, "validated": ok, "validation": reason,
            "provenance": {
                "generator": "invention_engine.v2",
                "mode": mode,
                "grammar_template": name,
                "salt": salt,
                "human_authored": ["grammar_templates", "validator", "evaluator", "ast_mutation_operator"],
                "machine_authored": ["template_or_archive_choice", "parameter_sampling_or_ast_mutation", "code_instantiation", "selection"],
            }
        }
        if ok:
            out.append(rec)
    return out
