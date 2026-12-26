import unittest

from experiments.stage25_36.paired_analysis import paired, pilot


def rows(effect=0.1, n=6, tasks=3, **change):
    out = [{"lineage": f"L{i}", "arm": arm, "task": f"t{i}-{t}", "eval_seed": 1, "compute": 4,
            "score": 0.3 + 0.02 * i + 0.01 * t + (effect if arm == "G1" else 0)}
           for i in range(n) for arm in ("G0", "G1") for t in range(tasks)]
    out[-1].update(change)
    return out


class Paired(unittest.TestCase):
    def test_known_effect_and_unit_is_lineage(self):
        r = paired(rows(), "G0", "G1", resamples=500)
        self.assertAlmostEqual(r["mean"], 0.1)
        self.assertEqual(r["n_lineage_pairs"], 6)
        self.assertEqual(paired(rows(tasks=30), "G0", "G1", resamples=500)["n_lineage_pairs"], 6)

    def test_refusals(self):
        for change, why in (({"task": "another"}, "identical tasks"), ({"compute": 5}, "unequal compute"),
                            ({"score": None}, "missing score"), ({"task": "t5-0"}, "appears twice")):
            with self.assertRaisesRegex(ValueError, why):
                paired(rows(**change), "G0", "G1")
        with self.assertRaisesRegex(ValueError, "lacks an arm"):
            paired(rows()[:-3], "G0", "G1")
        with self.assertRaisesRegex(ValueError, "at least two"):
            paired(rows(n=1), "G0", "G1")

    def test_pilot_arithmetic(self):
        p = pilot()["confirm"]
        self.assertAlmostEqual(p["mean_guided_minus_random"], -0.05894222932416464)
        self.assertAlmostEqual(p["sd_dividing_by_n"], 0.05419892790075425)
        self.assertAlmostEqual(p["sample_sd_dividing_by_n_minus_1"], 0.0571307, 6)


if __name__ == "__main__":
    unittest.main()
