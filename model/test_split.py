import unittest
import numpy as np

from get_data import DATA, FILES, SR
from split import partition, EXPECTED


class SplitTests(unittest.TestCase):
    def test_local_boundaries(self):
        self.assertEqual(partition("2020-07-18T05:59:59"), "train")
        self.assertEqual(partition("2020-07-18T06:00:00"), "validation")
        self.assertEqual(partition("2020-07-18T23:59:59"), "validation")
        self.assertEqual(partition("2020-07-19T00:00:00"), "test")

    @unittest.skipUnless((DATA / "rows.npz").exists(), "Run split.py first")
    def test_dates_and_groups(self):
        with np.load(DATA / "rows.npz") as rows:
            day, part, group, y = (rows[k] for k in ("day", "part", "group", "y"))
            self.assertEqual(len(day) + 2 + 362 + 4660, FILES[SR][1])
            self.assertEqual(len(set(day)), 13)
            for name, counts in EXPECTED.items():
                labels = y[part == name]
                self.assertEqual((labels.sum(), (~labels).sum()), counts)
            self.assertEqual(set(day[part == "validation"]), {"2020-07-18"})
            self.assertEqual(min(day[part == "test"]), "2020-07-19")
            self.assertEqual(max(day[part == "test"]), "2020-07-29")
            training = set(group[part == "train"])
            self.assertTrue(np.array_equal(rows["new"], [g not in training for g in group]))
