"""Check matching against small examples with no ImageNet weights or photos."""

import unittest

import numpy as np
import torch

from model import maps, route, score, trace


class MatchingTests(unittest.TestCase):
    def test_local_search_against_exhaustive_cosine(self):
        # The encoder produces normalized, nonnegative feature vectors.
        rng = np.random.default_rng(32)

        def vectors(n):
            x = rng.random((3, 5, n, 4), dtype=np.float32)
            return x / np.linalg.norm(x, axis=-1, keepdims=True)

        bank, query = vectors(3), vectors(2)
        budgets = (1, 2, 3)
        actual = maps(torch.from_numpy(bank), torch.from_numpy(query), budgets)
        for k, grid in zip(budgets, actual, strict=True):
            self.assertEqual(grid.shape, (2, 3, 5))
            for b, y, x in np.ndindex(grid.shape):
                expected = min(
                    1 - np.dot(query[y, x, b], bank[j, i, r])
                    for j, i, r in np.ndindex(3, 5, k)
                    if abs(y - j) <= 1 and abs(x - i) <= 1
                )
                self.assertAlmostEqual(grid[b, y, x], expected, places=6)

    def test_corner_does_not_wrap_and_diagonal_is_eligible(self):
        bank = torch.zeros(2, 3, 2, 2)
        bank[..., 1] = 1
        query = torch.tensor([1., 0.]).expand(2, 3, 1, 2)
        bank[0, 2, 0] = query[0, 0, 0]  # two columns away
        bank[1, 1, 1] = torch.tensor([.8, .6])
        first, both = maps(bank, query, (1, 2))
        self.assertEqual(first[0, 0, 0], 1)
        self.assertAlmostEqual(both[0, 0, 0], .2)
        points = trace(bank, query, both[0], ["a", "b"])
        self.assertEqual(len(points), 5)
        top = points[0]
        self.assertEqual((top["x"], top["y"]), (0, 0))
        self.assertEqual((top["rx"], top["ry"], top["reference"]), (1, 1, "b"))
        self.assertAlmostEqual(sum(p["distance"] for p in points) / 5, score(both[0]))
        both[0, 0, 0] = .9
        with self.assertRaisesRegex(ValueError, "Reference mismatch"):
            trace(bank, query, both[0], ["a", "b"])

    def test_score_counts_repeated_distances(self):
        grid = np.array([[0, .1, .2, .3], [.4, .5, .5, .8]])
        self.assertAlmostEqual(score(grid), (.3 + .4 + .5 + .5 + .8) / 5)

    def test_routing_uses_cell_center_and_only_diverts_alerts(self):
        # PCB1 starts at 9% of the width. Centers 3.5/48 and 4.5/48 straddle it.
        self.assertEqual(route("pcb1", 3, 17, "alert"), "edge_review")
        self.assertEqual(route("pcb1", 4, 17, "alert"), "alert")
        for raw in ("below", "review"):
            self.assertEqual(route("pcb1", 3, 17, raw), raw)
