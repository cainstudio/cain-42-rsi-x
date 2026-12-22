"""Writes the explicit contrast registry into prereg.json. The registry, not any name pattern, defines every inference."""
import json; from pathlib import Path
P = Path(__file__).resolve().parent / "prereg.json"; C = json.loads(P.read_text()); T1, T2, T3, T4, T5 = C["strata"]; BAND = [T1, T2, T3]; R = []          # primary strata: the problem type with headroom, near, larger and with shifted horizon. T4 and T5 test transfer only
def add(name, a, b, strata=BAND, cls=None, unit="quality"): R.append({"name": name, "a": a, "b": b, "strata": strata, "problem_class": cls, "unit": unit})
add("P1", "C", "A"); add("P2", "C", "B"); add("P3", "C", "E")
for s in BAND + [T4]: add("T:" + s, "C", "A", [s])
add("T:" + T5, "C", "A", [T5], None, "G0_sd"); add("T:far-packing", "C", "A", [T5], 1); add("T:far-dispatch", "C", "A", [T5], 2)
add("P3-far", "C", "E", [T5], None, "G0_sd"); add("B-A far", "B", "A", [T5], None, "G0_sd"); add("CB-B far", "CB", "B", [T5], None, "G0_sd"); add("E-A far", "E", "A", [T5], None, "G0_sd")
G = ["A", "S1", "S2", "S3", "S4", "S5", "S6", "S7", "C"]
for i in range(1, 9): add(f"G{i}-G{i-1}", G[i], G[i - 1])
for i in range(2, 9): add(f"G{i}-G0", G[i], "A")
add("LATE", "C", "S4")
for m in (2, 4, 8): add(f"C-D{m}", "C", f"D{m}"); add(f"D{m}-A", f"D{m}", "A")
for a, b in (("E", "A"), ("B", "A"), ("CB", "B"), ("H", "A"), ("C", "H"), ("RANDOM", "A"), ("PLACEBO", "A"), ("C", "PLACEBO")): add(f"{a}-{b}", a, b)
add("NULL AA-A", "AA", "A"); add("C-FT", "C", "FT"); add("C-FD", "C", "FD"); add("TS-T0", "TS", "T0"); add("Cx4-D4", "Cx4", "D4"); add("Cx4-Ex4", "Cx4", "Ex4")
for g in ("proposal", "vocab", "alloc", "gate", "rule", "library"): add("ABL " + g, "C", "C-" + g)
add("ABL scrambled", "C", "C-scrambled"); add("ABL only-library", "Conly-library", "A")
assert len({r["name"] for r in R}) == len(R) and all(n in {r["name"] for r in R} for v in C["families_of_tests"].values() for n in v)
C["contrasts"] = R; P.write_text(json.dumps(C, indent=1)); print(len(R), "contrasts registered")
