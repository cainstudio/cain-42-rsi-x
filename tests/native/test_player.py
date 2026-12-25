"""The compiled player: memory safety, equality with the Python originals, refusal of bad input, and the Python way out."""
import ctypes, random, shutil, subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import pytest
from improver.adaptive_improver.families import FAMILIES, play, start_solver
from improver.meta_improver import fast, worlds, yields

HERE = Path(__file__).resolve().parent
NAMES = [(f, f"native{i}", "develop", i, bool(i % 2)) for f in (*FAMILIES, *worlds.HELD_OUT) for i in range(25)]
compiled = yields.player()
needs = pytest.mark.skipif(not shutil.which("cc") or compiled is fast.Player, reason="no compiler")


@needs
def test_no_memory_error_and_no_undefined_behaviour(tmp_path):
    subprocess.run(["cc", "-g", "-O1", "-fsanitize=address,undefined", "-fno-sanitize-recover=all", "-ffp-contract=off", str(HERE / "fuzz_player.c"), "-o", str(tmp_path / "fuzz"), "-lm"], check=True)
    done = subprocess.run([str(tmp_path / "fuzz")], capture_output=True, text=True, timeout=300)
    assert done.returncode == 0 and "72000 plays" in done.stdout, done.stdout + done.stderr[-2000:]


@needs
def test_no_compiler_warnings(tmp_path):
    done = subprocess.run(["cc", "-Wall", "-Wextra", "-c", str(HERE.parents[1] / "improver/meta_improver/player.c"), "-o", str(tmp_path / "x.o")], capture_output=True, text=True)
    assert done.returncode == 0 and "warning" not in done.stderr, done.stderr


@needs
def test_generated_tasks_are_equal_in_every_byte():
    for name in NAMES:
        assert bytes(compiled(worlds.make_task(*name)).s) == bytes(compiled.make(*name).s), name


@needs
@pytest.mark.parametrize("seed", [0, 1, 2 ** 32 - 1, 2 ** 32, 2 ** 64 - 1, 20331225])
def test_random_stream_stays_in_step(seed):
    """Whole numbers, normal numbers and fractions mixed, also after thousands of draws."""
    draw = lambda r, i: r.randint(2, 20) if i % 3 == 0 else r.gauss(0, 1) if i % 3 == 1 else r.random()
    for skip in (0, 1, 2, 623, 624, 5000):
        r = random.Random(seed); [draw(r, i) for i in range(skip)]
        out = (ctypes.c_double * 300)()
        compiled.library.rng_draws(ctypes.c_uint64(seed), skip, 300, out)
        assert out[:] == [draw(r, i) for i in range(300)]


def test_every_player_gives_the_same_result():
    r = random.Random(7)
    for name in NAMES[::3]:
        t = worlds.make_task(*name)
        for sparse in (1, .3, 0):
            s = {**start_solver(), "weights": [r.gauss(0, 1) * (r.random() < sparse) for _ in range(16)]}
            assert fast.Player(t).play(s) == compiled.make(*name).play(s) == play(t, s)


@pytest.mark.parametrize("weights", [[float("nan")] * 16, [float("inf")] * 16, [1.0] * 15, [101.0] * 16, ["1"] * 16, None])
def test_bad_weights_never_reach_the_compiled_code(weights):
    for kind in (compiled, fast.Player):
        with pytest.raises((ValueError, TypeError)):
            kind.play_all({**start_solver(), "weights": weights}, [kind.make(*NAMES[0])])


@pytest.mark.parametrize("name", [("NOPE", "a", "develop", 1), ("PACK", "a", "secret", 1)])
def test_unknown_families_and_splits_are_refused(name):
    with pytest.raises(ValueError):
        compiled.make(*name)


@needs
def test_too_large_tasks_are_refused():
    t = worlds.make_task(*NAMES[0])
    for field, value in (("values", 1.0), ("cost_a", 1), ("cost_b", 1), ("due", 10 ** 6)):
        setattr(t, field, [value] * 33)
    with pytest.raises((ValueError, IndexError)):
        compiled(t)


def test_a_player_that_differs_or_cannot_be_built_is_not_used(monkeypatch):
    good = [{**start_solver(), "weights": [1.0] * 16}]
    monkeypatch.setattr(fast, "play", lambda t, s: 0.5)
    assert fast.compile_player(NAMES[:2], good) is None
    monkeypatch.setattr(fast.shutil, "which", lambda name: None)
    assert fast.compile_player(NAMES[:2], good) is None


@needs
def test_threads_do_not_disturb_each_other():
    tasks, s = [compiled.make(*n) for n in NAMES], {**start_solver(), "weights": [.5] * 16}
    want = compiled.play_all(s, tasks)
    with ThreadPoolExecutor(8) as pool:
        assert all(x == want for x in pool.map(lambda _: compiled.play_all(s, tasks), range(200)))
