"""The score for searches (tools/next_step.py): what it must get right whatever the numbers in it are."""
import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
import numpy as np
import next_step
from next_step import Graph, Learned, gain, level, scores

LADDER = (12_000, 36_000, 108_000, 324_000)


class Level(unittest.TestCase):
    def test_one_block_too_many(self):
        self.assertEqual(level([15, 14, 14]), 14)
        self.assertEqual(level([15, 15, 3]), 14.5)

    def test_light_segments_do_not_count(self):
        heavy = [15, 15, 14, 13]
        self.assertEqual(level(heavy), level(heavy + [2] * 30))


class Score(unittest.TestCase):
    def graph(self, middle, variance=0.1, size=20, **learned):
        return Graph(Learned(**learned), middle, variance, size)

    def score(self, graph, best):
        return float(scores([graph], best, LADDER)[0][0])

    def score_of_one(self, graph, steps):
        return float(scores([graph], 15, [steps])[0][0])

    def test_all_at_once_is_the_same(self):
        many = [self.graph(middle, size=size) for middle in (14, 15, 16) for size in (10, 20)]
        together = scores(many, 15, LADDER)[0]
        for graph, score in zip(many, together):
            self.assertAlmostEqual(self.score(graph, 15), float(score))

    def test_gain(self):
        rng = np.random.default_rng(1)
        real = np.maximum(0, 15 - (15.2 + 0.4 * rng.normal(size=10 ** 6))).mean()
        self.assertAlmostEqual(float(gain(15, 15.2, 0.4)), real, places=2)

    def test_lighter_is_better(self):
        scores = [self.score(self.graph(middle), 15) for middle in (14, 14.5, 15, 15.5, 16)]
        self.assertEqual(scores, sorted(scores, reverse=True))

    def test_large_flyers_only_cost_time(self):
        small, large = self.graph(14.5, size=10), self.graph(14.5, size=30)
        self.assertEqual(small.chance(36_000, 15), large.chance(36_000, 15))
        self.assertGreater(self.score(small, 15), self.score(large, 15))

    def test_same_for_every_push_limit(self):
        self.assertAlmostEqual(self.score(self.graph(14.4), 15), self.score(self.graph(4.4), 5))

    def test_looking_ahead_is_never_worse(self):
        graph = self.graph(14.8, 0.3)
        self.assertGreaterEqual(self.score(graph, 15), max(self.score_of_one(graph, steps) for steps in LADDER))

    def test_builds_make_it_surer(self):
        graph = self.graph(15, 1.0)
        for _ in range(8):
            graph.saw([15, 14, 14], 25_000)
        self.assertLess(abs(graph.middle - 14), 0.1)
        self.assertLess(graph.variance, 0.03)

    def test_a_child_is_worse_at_first(self):
        graph = self.graph(14.5)
        self.assertGreater(self.score(graph, 15), self.score(graph.child(), 15))


class Here(unittest.TestCase):
    def test_learns_from_the_search_itself(self):
        rng = np.random.default_rng(1)
        steps, size = rng.choice(LADDER, 400), rng.integers(10, 30, 400)
        times = [(s, n, 0.5 + 20 * s * n / 1e6) for s, n in zip(steps, size)]
        new = Learned().here(rng.normal(1.5, 0.5, 400), [(x, 0.01) for x in rng.normal(0, 0.2, 400)], times, [2.0] * 400)
        self.assertAlmostEqual(new.luck, 0.2, delta=0.06)
        self.assertAlmostEqual(new.child[0], 1.5, delta=0.1)
        self.assertAlmostEqual(new.seconds[1], 20, delta=2)
        self.assertEqual(new.think, 2)


if __name__ == '__main__':
    unittest.main()
