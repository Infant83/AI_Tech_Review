"""Replay the DQE notebook arithmetic and check the saved proof receipt without an SDK."""
import hashlib
import json
import math
import runpy
import unittest
from fractions import Fraction
from pathlib import Path


LAB = Path(__file__).resolve().parents[1] / "daily_research_review/dqe-labs"
WIND = LAB.parent / "2026-12-28_dqe-lecture-wind/lab"
FORMAL = LAB / "formal"
LESSONS = set(range(1, 25))

# Reference outcomes in the units the learner reads, independent of the flag encoding.
EXPECTED = {
    1: (75, "%"), 2: (math.exp(-1.8), "k(A)/k(B)"), 3: (108/11, "회"),
    4: (3/4, "비중"), 5: (94.21271649576137, "%"), 6: (3220, "달러"),
    7: (0.14, "eV"), 8: (0.2, "상자"), 9: (5.5, "점"),
    10: (90.56745349601122, "%"), 11: (3.52, "%"), 12: (60, "MW"),
    13: (50, "%"), 14: (2, "건"), 15: (1, "개"), 16: (1600, "건"),
    17: (100 * (0.75**4 - 0.75**9), "%p"), 18: (50, "%"), 19: (0.2, "억 원"),
    20: (0.7, "점수"), 21: (2/3, "만 원"), 22: (2, "kJ/mol"),
    23: (8, "(m/s²)²"), 24: (-4, "천 원"),
}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


class DQEUniversityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.recipes = runpy.run_path(str(LAB / "notebook_recipes.py"))["RECIPES"]
        cls.cases = runpy.run_path(str(FORMAL / "cases.py"))["CASES"]
        cls.report = json.loads((FORMAL / "review.json").read_text(encoding="utf-8"))

    def test_notebook_goals_and_unit_conversions(self):
        self.assertEqual(set(self.recipes), LESSONS)
        self.assertEqual(set(self.cases), LESSONS)
        replay = self.report["model_replay"]
        self.assertEqual(set(replay), {f"dqe{i:02}" for i in LESSONS})
        zero_rows = set()
        count = 0
        for i in sorted(LESSONS):
            with self.subTest(lesson=i):
                record = replay[f"dqe{i:02}"]
                file = LAB / "models" / f"{i:02}.py" if i < 24 else WIND / "wind_reference.py"
                self.assertEqual((record["model"], record["sha256"]), (file.name, sha(file)))
                model = runpy.run_path(str(file))
                if i < 24:
                    p, z = zip(*[(w, t) for _, w, t in model["rows"]])
                    fix = model["fix"]
                else:
                    p = [Fraction(j, 10) for j in range(1, 5)]
                    d, z, target, amount = model["contract"](p)
                    self.assertEqual((d, target, amount), ([-240, -40, 40, 40], Fraction(59, 70), -4))
                    fix = 1

                k, weights, scale, levels = self.cases[i]
                self.assertEqual((k, record["fix"]), (fix, fix))
                self.assertEqual(record["rounded_conditionals"], i in (2, 10))
                self.assertLessEqual(record["max_float_difference"], 1e-14)
                self.assertEqual(record["rows"], len(p))
                count += len(p)
                source, conversion, label = self.recipes[i]
                # Run just the repository's worked exercise in a fresh notebook namespace.
                ns = {name: getattr(math, name) for name in ("sqrt", "exp", "hypot", "sin", "pi")}
                ns["p"] = list(map(float, p))
                exec(source, ns)
                goal = ns["goal"]
                exact = []
                for j, (w, t, g, u, v) in enumerate(zip(p, z, goal, weights, levels, strict=True)):
                    self.assertTrue(0 <= g <= 1)
                    self.assertAlmostEqual(g, float(t), delta=1e-14)
                    self.assertAlmostEqual(float(w), u/sum(weights), delta=1e-14)
                    self.assertAlmostEqual(g, v/scale, delta=1e-14)
                    exact.append(Fraction(u*v, sum(weights)*scale))
                    if w == 0:
                        zero_rows.add((i, j))
                        self.assertEqual(exact[j], 0)
                if i == 10:
                    # Rounding the barriers to the displayed 53.72 / 67.86 changes both rates.
                    for g, se in zip(goal, (10, 5), strict=True):
                        low = 82 - 2*math.hypot(se, se)
                        self.assertAlmostEqual(g, 1/(1+math.exp(-low/30)), delta=1e-14)
                        self.assertGreater(abs(g - 1/(1+math.exp(-round(low, 2)/30))), 1e-7)
                self.assertEqual(sum(exact), Fraction(record["solution"]))
                self.assertEqual(sum(exact) - exact[k], Fraction(record["starter"]))
                self.assertGreater(exact[k], 0)
                joint = [w*g for w, g in zip(ns["p"], goal, strict=True)]
                ns.update(joint=joint, a=math.fsum(joint))
                self.assertAlmostEqual(ns["a"], float(sum(exact)), delta=1e-14)
                expected, unit = EXPECTED[i]
                self.assertIn(unit, label)
                self.assertAlmostEqual(eval(conversion, ns), expected, delta=1e-10)
        self.assertEqual(count, 76)
        self.assertEqual(zero_rows, {(3, 3), (6, 0), (23, 0)})

    def test_wind_qmod_repair(self):
        wind = runpy.run_path(str(WIND / "wind_reference.py"))
        record = self.report["model_replay"]["dqe24"]
        for stage, numerator in (("starter", 49), ("solution", 59)):
            path = WIND / f"wind_{stage}.qmod"
            self.assertEqual(record["qmod"][path.name], sha(path))
            p, rotations = wind["read_lab"](path)
            self.assertEqual(p, [Fraction(j, 10) for j in range(1, 5)])
            state = wind["state_vector"](p, rotations)
            self.assertAlmostEqual(sum(x*x for x in state[1::2]), numerator/70, delta=1e-14)
            self.assertEqual(Fraction(record[stage]), Fraction(numerator, 70))

    def test_formal_receipt_matches_proofs_and_negative_controls(self):
        names = {"upper", "normalized", "restore", "boundary", "wind"}
        names.update(f"dqe{i:02}" for i in LESSONS)
        sources = ("Flag.lean", "Flag.v", "cases.py", "verify.py")
        self.assertEqual(self.report["source_sha256"], {f: sha(FORMAL / f) for f in sources})
        self.assertEqual(self.report["formal"], "PROVED_FOR_SPEC")
        lean, rocq = self.report["lean"], self.report["rocq"]
        for tool in (lean, rocq):
            self.assertEqual((tool["status"], tool["control"]), ("CHECKED", "REJECTED"))
        self.assertEqual(set(lean["axioms"]), names)
        for axioms in lean["axioms"].values():
            self.assertIn(axioms, ([], ["propext"]))
        self.assertCountEqual(rocq["closed_under_global_context"], names)
        self.assertIn("wind flag = 60 is false", lean["diagnostic"])
        self.assertIn('Unable to unify "60" with "flag', rocq["diagnostics"][0])
        self.assertIn("in proof wind", rocq["diagnostics"][1])


if __name__ == "__main__":
    unittest.main()
