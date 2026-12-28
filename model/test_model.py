import unittest

import numpy as np

from patterns import SIGNS, pattern_score
from review import redact, safe_cell, sample_indices
from score import score99


class ModelTests(unittest.TestCase):
    def test_score_boundaries_and_monotonicity(self):
        cuts = [2, 3, 1, 0]
        risks = np.linspace(-100, 100, 20001)
        values = np.array([score99(x, cuts) for x in risks])
        self.assertTrue(np.all(np.diff(values) <= 0))
        self.assertEqual((values.min(), values.max()), (1, 99))
        np.testing.assert_array_equal(values <= 20, risks > 2)
        np.testing.assert_array_equal(values <= 50, risks > 1)
        np.testing.assert_array_equal(values <= 80, risks > 0)
        self.assertEqual(score99(1, [1, 1, 1, 1]), 81)

    def test_patterns_are_distinct_hits(self):
        self.assertEqual(len(SIGNS), 25)
        self.assertEqual(pattern_score("get /"), 0)
        self.assertEqual(pattern_score("<script <script"), 1)

    def test_private_exports(self):
        self.assertTrue(safe_cell("  =1").startswith("'"))
        self.assertEqual(redact("cookie: sample\nuser=test"), "cookie: [removed]\nuser=[removed]")
        ids = sample_indices(300)
        self.assertEqual(len(set(ids)), 200)
        np.testing.assert_array_equal(ids, sample_indices(300))
