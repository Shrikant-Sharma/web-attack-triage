import unittest

import numpy as np
from sklearn.metrics import average_precision_score

from stats_triage import cutoff, summarize


class StatsTests(unittest.TestCase):
    def test_conservative_ties(self):
        scores = np.array([5, 3, 3, 3, 1, 1, 1, 0])
        boundary = cutoff(scores, 4)
        self.assertEqual(boundary, 3)
        self.assertEqual((scores > boundary).sum(), 1)
        self.assertEqual(cutoff(scores, 1000), 5)

    def test_ties_and_multiple_cuts(self):
        y = [0, 1, 0, 1, 1, 0]
        scores = [4, 4, 3, 3, 2, 1]
        metrics = summarize(y, scores, range(6), [3, 4, 0], repeats=0)
        expected = [average_precision_score(y, scores), 1/3, 1/3, 0, 0, 1, 1]
        np.testing.assert_allclose([m[0] for m in metrics], expected)

    def test_resampling_matches_repeating_whole_groups(self):
        y = np.array([0, 1, 0, 1, 1, 1, 0, 0, 0])
        scores = np.array([4, 4, 3, 4, 2, 2, 1, 1, 3])
        groups = np.array([0, 0, 1, 2, 2, 2, 3, 3, 3])
        actual = summarize(y, scores, groups, [2], repeats=80, seed=42)
        rng = np.random.default_rng(42)
        expected = []
        for _ in range(80):
            choice = rng.integers(4, size=4)
            rows = np.concatenate([np.flatnonzero(groups == g) for g in choice])
            labels, risk = y[rows], scores[rows]
            ap = average_precision_score(labels, risk) if labels.any() else np.nan
            recall = (risk[labels == 1] > 2).mean() if labels.any() else np.nan
            fpr = (risk[labels == 0] > 2).mean() if not labels.all() else np.nan
            expected.append((ap, recall, fpr))
        for metric, samples in zip(actual, np.array(expected).T):
            np.testing.assert_allclose(metric[1:3], np.nanpercentile(samples, [2.5, 97.5]))
            self.assertEqual(metric[3], np.isfinite(samples).sum())

    def test_no_attacks_or_one_attack_group(self):
        ap, recall, fpr = summarize([0, 0], [1, 0], ["a", "b"], [0], repeats=20)
        self.assertTrue(np.isnan(ap[0]) and np.isnan(recall[0]))
        self.assertEqual((ap[3], recall[3], fpr[3]), (0, 0, 20))
        ap, recall, fpr = summarize([1, 1, 0, 0], [1, 0, 1, 0], [1, 1, 2, 3], [0], repeats=20)
        self.assertTrue(np.isnan(ap[1]) and np.isnan(recall[1]))
        self.assertTrue(np.isfinite(fpr[1]))
        self.assertEqual(recall[0], 0.5)

    def test_empty_slice_and_no_cuts(self):
        self.assertTrue(np.isnan(summarize([], [], [], [0])[0][0]))
        self.assertEqual(len(summarize([1, 0], [1, 0], [1, 2], [], repeats=3)), 1)
