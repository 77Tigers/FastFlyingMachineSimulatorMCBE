"""The search for graphs (tools/breed.py), without building anything: what it believes of graphs, and how it walks from graph to graph on paper."""
import os, random, sys, time, types, unittest
sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'tools'))
import breed
from breed import Search, Walk


class Numbers:
    """Instead of graphs: an inner form is a number, and that is also what the estimate expects."""
    up = False

    def design(self, size, rng):
        return rng.uniform(20, 30), 0

    def child(self, inner, rng, loads):
        return max(15, inner + rng.gauss(0, 0.3))

    def inner(self, graph):
        return graph

    def graph(self, inner):
        return inner


def search():
    s = Search(Numbers(), 'nowhere', 1)
    s.ask = lambda graph: (graph, [graph])
    return s


class Breed(unittest.TestCase):
    def setUp(self):
        before = breed.name_of
        breed.name_of = str
        self.addCleanup(setattr, breed, 'name_of', before)

    def test_a_new_graph_is_as_heavy_as_its_estimate_says_corrected_by_what_was_built(self):
        s = search()
        self.assertAlmostEqual(s.paper(16, 10).middle, 16)
        s.papers = [(16 + k / 100, 17 + k / 100) for k in range(20)]
        self.assertAlmostEqual(s.paper(16, 10).middle, 17, places=1)
        self.assertAlmostEqual(s.paper(30, 10).middle, 30, places=1)  # nothing like that was built
        unlucky = types.SimpleNamespace(off=[1.0] * 8)
        self.assertAlmostEqual(s.paper(16, 10, unlucky).middle, 17.8, places=1)

    def test_a_walk_gets_to_light_graphs_and_says_when_it_is_there(self):
        s, walk = search(), Walk((0, 0), 10)
        self.assertFalse(walk.over())
        end = time.time() + 30
        while not walk.over() and time.time() < end:
            walk.go(s, random.Random(walk.asked), time.time() + 0.05)
        self.assertLess(walk.lightest, 15.5)
        self.assertLessEqual(len(walk.drafts), 2 * breed.DRAFTS)
        s.walks[walk.name] = walk
        graph, expected = s.make('design', walk, random.Random(1), time.time())
        self.assertEqual(expected, walk.lightest)
        self.assertNotIn(str(graph), walk.drafts)

    def test_what_is_known_in_two_ways_is_between_them_and_surer(self):
        s = search()
        one, two = s.paper(16, 10), s.paper(18, 10)
        both = one.also(two)
        self.assertTrue(one.middle < both.middle < two.middle and both.variance < one.variance)


if __name__ == '__main__':
    unittest.main()
