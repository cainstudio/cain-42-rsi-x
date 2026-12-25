"""The same player as `families.play`, prepared once per task so that it runs faster. Results are equal to the last bit (tested)."""
from __future__ import annotations
import ctypes, hashlib, math, shutil, subprocess, sys, tempfile
from functools import lru_cache
from pathlib import Path
from improver.adaptive_improver.families import FAMILIES, NO_DUE, check_solver, play, variant
from .worlds import PARENTS, SPLITS, make_task


class Player:
    """In Python. Always available, used when nothing can be compiled."""
    @classmethod
    def make(cls, *name):
        return cls(make_task(*name))

    def __init__(self, t):
        n, vmax = len(t.values), max(t.values)
        self.t, self.n, self.vmax = t, n, vmax
        rank = {i: k / n for k, i in enumerate(sorted(range(n), key=lambda i: t.values[i]))}
        v = [x / vmax for x in t.values]; a = [x / 20 for x in t.cost_a]; b = [x / 20 for x in t.cost_b]
        self.v, self.due = v, [min(x, 400) / 100 for x in t.due]
        self.fixed = {0: v, 1: a, 2: b, 3: [x / (y + .05) for x, y in zip(v, a)], 5: self.due, 10: [x * x for x in v],
                      11: [x * y for x, y in zip(a, b)], 12: [i / n for i in range(n)], 13: [(i * 7 % n) / n for i in range(n)],
                      14: [rank[i] for i in range(n)]}
        self.near = [[] for _ in range(n)]
        for i, j in t.links:
            self.near[i].append(j); self.near[j].append(i)
        self.linked, self.timed = bool(t.links), any(d < NO_DUE for d in t.due)
        self.tight = t.limit_a < 10 ** 6 or t.limit_b < 10 ** 6

    @classmethod
    def play_all(cls, solver, tasks):
        return [t.play(solver) for t in tasks]

    def play(self, solver) -> float:
        w = check_solver(solver); t = self.t; n = self.n
        used = [k for k in range(16) if w[k]]
        ca, cb, due, values, near = t.cost_a, t.cost_b, t.due, t.values, self.near
        a, b, clock, total, left = t.limit_a, t.limit_b, 0, 0.0, list(range(n))
        sqrt = math.sqrt
        while True:
            can = [i for i in left if ca[i] <= a and cb[i] <= b and clock + ca[i] <= due[i]]
            m = len(can)
            if m < 2:   # nothing to choose
                if m:
                    total += values[can[0]]
                return total / t.optimum
            scores = [0.0] * m
            hits = None
            for k in used:
                if k in self.fixed:
                    f = self.fixed[k]; column = [f[i] for i in can]
                elif k == 4:
                    x, y = max(a, 1), max(b, 1)
                    column = [max(ca[i] / x, cb[i] / y) for i in can]
                elif k == 6:
                    d = self.due; column = [d[i] - (clock + ca[i]) / 100 for i in can]
                elif k == 15:
                    if self.timed:
                        slack = [(ca[j], cb[j], due[j] - clock) for j in can]
                        column = []
                        for i in can:
                            p, q, c = a - ca[i], b - cb[i], ca[i]
                            column.append(sum([x <= p and y <= q and c + x <= z for x, y, z in slack]) / n)
                    elif self.tight:
                        cost = [(ca[j], cb[j]) for j in can]; column = []
                        for i in can:
                            p, q = a - ca[i], b - cb[i]
                            column.append(sum([x <= p and y <= q for x, y in cost]) / n)
                    else:
                        continue   # everything fits: the feature is the same for all
                else:
                    if hits is None:
                        if self.linked:
                            alive = set(can); hits = [[values[j] for j in near[i] if j in alive] for i in can]
                            worth = [sum(h) / self.vmax for h in hits]
                        else:
                            hits, worth = [()] * m, [0.0] * m
                    if k == 7:
                        column = [len(h) / 5 for h in hits]
                    elif k == 8:
                        column = worth
                    else:
                        column = [self.v[i] / (h + .2) for i, h in zip(can, worth)]
                mean = sum(column) / m
                spread = sqrt(sum([(x - mean) ** 2 for x in column]) / m)
                if spread > 1e-9:
                    c = w[k]
                    scores = [s + c * (x - mean) / spread for s, x in zip(scores, column)]
            pick = can[scores.index(max(scores))]
            total += values[pick]
            out = near[pick]
            left = [i for i in left if i != pick and i not in out]
            a -= ca[pick]; b -= cb[pick]
            if due[pick] < NO_DUE:
                clock += ca[pick]


class _Task(ctypes.Structure):
    _fields_ = [(x, ctypes.c_int) for x in ("n", "linked", "timed", "tight")] + [("limit_a", ctypes.c_long), ("limit_b", ctypes.c_long),
               ("optimum", ctypes.c_double), ("vmax", ctypes.c_double), ("values", ctypes.c_double * 32), ("fixed", ctypes.c_double * 512),
               ("a", ctypes.c_long * 32), ("b", ctypes.c_long * 32), ("due", ctypes.c_long * 32), ("near_n", ctypes.c_int * 32), ("near", ctypes.c_int * 32 * 32)]


class _Recipe(ctypes.Structure):
    _fields_ = [(x, ctypes.c_int) for x in ("n", "pack_a", "pack_b", "jobs", "link", "by_value", "chain")] + [
        (x, ctypes.c_double) for x in ("spread", "corr", "rest", "part_a", "part_b", "horizon", "density")]


_weights = ctypes.c_double * 16


@lru_cache(maxsize=4096)
def _recipe(family, name, shift):
    """What worlds.make_task takes from the variant of a family, as numbers."""
    first, second = PARENTS.get(family, (family, family)); mixed = first != second
    v, w = variant(first, name), variant(second, name); hard = .85 if shift else 1.0
    both = (first, second); pack = v if first == "PACK" else w; more = .15 if mixed else 0
    return _Recipe(int(v["n"]) + (3 if shift else 0), "PACK" in both and "JOBS" not in both, "PACK" in both, "JOBS" in both, "LINK" in both, family in ("PACK", "LINK"),
                   family == "JOBS", v["spread"], v["corr"], math.sqrt(1 - v["corr"] ** 2), (pack["tight"] + more) * hard, (pack["tight_b"] + more) * hard, v["tight"] * hard,
                   w["density"] * (.6 if mixed else 1.0))


class CompiledPlayer(Player):
    library = None

    def __init__(self, t):
        super().__init__(t)
        n = self.n; s = self.s = _Task(n, self.linked, self.timed, self.tight, t.limit_a, t.limit_b, t.optimum or 0.0, self.vmax)
        for name, xs in (("values", t.values), ("a", t.cost_a), ("b", t.cost_b), ("due", t.due)):
            getattr(s, name)[:n] = xs
        zero = (0.0,) * n
        s.fixed[:16 * n] = [x for item in zip(*(self.fixed.get(k, zero) for k in range(16))) for x in item]
        for i, xs in enumerate(self.near):
            if xs:
                s.near_n[i] = len(xs); s.near[i][:len(xs)] = xs
        self.address = ctypes.addressof(s)

    @classmethod
    def make(cls, family, name, split, idx, shift=False):
        """The task of worlds.make_task, generated in C from the same random stream."""
        if split not in SPLITS or family not in (*FAMILIES, *PARENTS):
            raise ValueError("unknown_split_or_family")
        parts = ("mixed-task", family, name, split, idx, shift) if shift or family in PARENTS else ("item-task", family, name, split, idx)
        self = cls.__new__(cls); self.s = _Task(); self.address = ctypes.addressof(self.s)
        cls.library.make_task(ctypes.byref(_recipe(family, name, bool(shift))), int.from_bytes(hashlib.sha256("|".join(map(str, parts)).encode()).digest()[:8], "big"), self.address)
        return self

    @classmethod
    def best(cls, t) -> float:
        """The same number as families.optimum or worlds.exact for this task."""
        order = sorted(range(len(t.values)), key=(lambda i: -t.values[i]) if t.domain in ("PACK", "LINK") else (lambda i: t.due[i]))
        held = cls(t)     # keeps the memory alive during the call
        return cls.library.optimum(held.address, (ctypes.c_int * 32)(*order), t.domain == "JOBS")

    def play(self, solver) -> float:
        return self.play_all(solver, [self])[0]

    @classmethod
    def play_all(cls, solver, tasks):
        out = (ctypes.c_double * len(tasks))()
        cls.library.play_all((ctypes.c_void_p * len(tasks))(*[t.address for t in tasks]), len(tasks), _weights(*check_solver(solver)), out)
        return out[:]


def compile_player(names, solvers):
    """Build player.c into a private folder and use it only if it repeats the Python originals exactly on the given examples.

    names: [(family, name, split, number, harder)]."""
    if sys.version_info < (3, 12) or not shutil.which("cc"):
        return None
    with tempfile.TemporaryDirectory() as folder:   # mode 700; the loaded library stays usable after the folder is gone
        path = Path(folder) / "player.so"
        built = subprocess.run(["cc", "-O3", "-march=native", "-fno-builtin-pow", "-fno-math-errno", "-ffp-contract=off", "-shared", "-fPIC",
                                str(Path(__file__).with_name("player.c")), "-o", str(path), "-lm"], capture_output=True)
        if built.returncode:
            return None
        library = ctypes.CDLL(str(path))
    pointer = ctypes.c_void_p
    library.play_all.restype, library.play_all.argtypes = None, (pointer, ctypes.c_int, pointer, pointer)
    library.optimum.restype, library.optimum.argtypes = ctypes.c_double, (pointer, pointer, ctypes.c_int)
    library.make_task.restype, library.make_task.argtypes = None, (pointer, ctypes.c_uint64, pointer)
    kind = type("CompiledPlayer", (CompiledPlayer,), {"library": library})
    for name in names:
        t = make_task(*name); own, made = kind(t), kind.make(*name)
        if bytes(own.s) != bytes(made.s) or round(kind.best(t), 6) != t.optimum or any(p.play(s) != play(t, s) for p in (own, made) for s in solvers):
            return None
    return kind
