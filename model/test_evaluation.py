import unittest
import numpy as np

from distinct import distinct_table
from get_data import DATA
from score import DENOMINATORS
from train import VECTOR


class EvaluationTests(unittest.TestCase):
    def test_distinct_uses_exact_text_not_group(self):
        # Two normal texts share a group. A third text also has an attack label.
        data = dict(y=np.array([False, False, False, False, True]),
                    group=np.array([0, 0, 0, 1, 1]), tid=np.array([0, 0, 1, 2, 2]),
                    scores=np.array([[3, 3, 1, 0, 0], [0, 0, 0, 0, 0]]),
                    new=np.ones(5, dtype=bool), day=np.repeat("test", 5))
        lines = distinct_table(data, data, [[1, 3], [1, 3]])
        line = next(line for line in lines if line.startswith("| All test | Logistic"))
        self.assertIn("2/4", line)
        self.assertIn("1/3", line)
        self.assertIn("0/3", line)

    @unittest.skipUnless((DATA / "calibration.npz").exists(), "Run score.py first")
    def test_calibration_and_score_alignment(self):
        import json
        with np.load(DATA / "calibration.npz") as cal:
            for scores, cuts in zip(cal["normal"], cal["cuts"]):
                for c, denom in zip(cuts, DENOMINATORS):
                    self.assertLessEqual((scores > c).sum(), len(scores) // denom)
        with np.load(DATA / "rows.npz") as rows, np.load(DATA / "model.npz") as model:
            valid, test = rows["part"] == "validation", rows["part"] == "test"
            np.testing.assert_array_equal(model["validation_records"], rows["record"][valid])
            self.assertEqual(model["best"], np.argmax(model["validation_ap"]))
            with np.load(DATA / "test.npz") as held:
                np.testing.assert_array_equal(held["record"], rows["record"][test])
                ids = np.r_[rows["tid"][valid][::1000], held["tid"][::1000]]
                expected = np.r_[model["validation"][::1000], held["scores"][0, ::1000]]
            wanted = set(ids)
            with (DATA / "texts.jsonl").open(encoding="utf-8") as stream:
                texts = {i: json.loads(line) for i, line in enumerate(stream) if i in wanted}
            X = VECTOR.transform(texts[i] for i in ids)
            np.testing.assert_allclose(X @ model["weights"] + model["intercept"], expected,
                                       rtol=0, atol=1e-10)
