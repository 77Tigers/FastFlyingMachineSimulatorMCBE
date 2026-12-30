"""The score for searches (tools/next_step.py): what it must get right whatever the numbers in it are."""
import math, sys, unittest, unittest.mock
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
import numpy as np
from scipy.optimize import minimize
import next_step
from next_step import Graph, Learned, Onward, gain, level, scores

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
        z = rng.normal(size=10 ** 6)
        for light, heavy in ((0.4, 0.4), (0.3, 0.8)):
            off = np.where(rng.random(len(z)) < light / (light + heavy), -light, heavy) * np.abs(z)
            for middle in (14.8, 15, 15.2):
                self.assertAlmostEqual(float(gain(15, middle, light, heavy)), np.maximum(0, 15 - middle - off).mean(), places=2)
                self.assertAlmostEqual(float(next_step.below(15, middle, light, heavy)), (middle + off < 15).mean(), places=2)

    def test_lighter_is_better(self):
        scores = [self.score(self.graph(middle), 15) for middle in (14, 14.5, 15, 15.5, 16)]
        self.assertEqual(scores, sorted(scores, reverse=True))

    def test_size_is_never_a_penalty(self):
        small, large = self.graph(14.5, size=10), self.graph(14.5, size=30)
        self.assertEqual(small.chance(36_000, 15), large.chance(36_000, 15))
        self.assertEqual(self.score(small, 15), self.score(large, 15))
        small, large = self.graph(14.5, size=10, large=-0.1), self.graph(14.5, size=60, large=-0.1)
        self.assertLess(self.score(small, 15), self.score(large, 15))

    def test_same_for_every_push_limit(self):
        self.assertAlmostEqual(self.score(self.graph(14.4), 15), self.score(self.graph(4.4), 5))

    def test_looking_ahead_is_never_worse(self):
        graph = self.graph(14.8, 0.3)
        self.assertGreaterEqual(self.score(graph, 15), max(self.score_of_one(graph, steps) for steps in LADDER))

    def test_only_what_can_be_done_in_time(self):
        self.assertEqual(float(scores([self.graph(14.5, size=1000)], 15, LADDER, 5)[0][0]), 0)

    def test_builds_make_it_surer(self):
        graph = self.graph(15, 1.0)
        for _ in range(8):
            graph.saw(14, next_step.REFERENCE)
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
        new = Learned().here([], rng.normal(1.5, 0.5, 400), times, [2.0] * 400)
        self.assertAlmostEqual(new.child[0], 1.5, delta=0.1)
        self.assertAlmostEqual(new.seconds[1], 20, delta=2)
        self.assertEqual(new.think, 2)

    def test_far_guesses_do_not_stop_it(self):
        """The minimizer may look anywhere; once that was too far for `exp`, and a search lost a thread."""
        def far(cost, start, **_):
            self.assertTrue(math.isfinite(cost(start + 1000)) and math.isfinite(cost(start - 1000)))
            return minimize(cost, start, **_)
        with unittest.mock.patch.object(next_step, 'minimize', far):
            Learned().from_builds([[(12_000, 15.0, 20), (36_000, 14.5, 20)]])

    def test_not_fooled_by_lucky_graphs(self):
        """Only the graphs with the lightest short builds get a long one, as in a search."""
        rng, truth = np.random.default_rng(2), Learned(curve=(-0.8, 0.08), luck=0.5, own=0.01)
        levels = rng.normal(20, 0.5, 600)
        build = lambda y, steps: (steps, float(y + truth.lighter(steps, 20) + rng.normal(0, truth.luck)), 20)
        builds = [[build(y, 12_000)] for y in levels]
        for i in sorted(range(600), key=lambda i: builds[i][0][1])[:120]:
            builds[i].append(build(levels[i], 324_000))
        new = Learned().from_builds(builds)
        self.assertLess(new.unsure, Learned().unsure)
        real, naive = (float(f(324_000, 20) - f(12_000, 20)) for f in (truth.lighter, Learned().lighter))
        self.assertLess(abs(float(new.lighter(324_000, 20) - new.lighter(12_000, 20)) - real), abs(naive - real) / 2)


class OnwardSteps(unittest.TestCase):
    def test_lighter_flyers_give_more(self):
        near, far = Onward().gains('change', 1333, [0, 0.5], [[], []], [0, 0])
        self.assertGreater(near, far)
        self.assertGreater(far, 0)

    def test_what_gave_nothing_is_tried_less(self):
        onward = Onward()
        fresh, tried, busy, lucky = onward.gains('on', 1333, [0] * 4, [[], [0.1] * 10, [], [-0.5]], [0, 0, 3, 0])
        self.assertGreater(fresh, tried)
        self.assertGreater(fresh, busy)
        self.assertGreater(lucky, fresh)
        for _ in range(100):
            onward.saw('on', 1333, 0.2)
        self.assertLess(onward.gains('on', 1333, [0], [[]], [0])[0], fresh / 5)


if __name__ == '__main__':
    unittest.main()
