import collections
import sys
import unittest
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1] / 'tools'))
import graphs


def space(words, push, pull):
    """A Space with these words and these tables {(source, victim): ticks}, without asking the builder for them."""
    made = object.__new__(graphs.Space)
    made.words, made.m, made.cycle = words, words[0].count('1'), len(words[0])
    made.by = dict(push=collections.defaultdict(set, push), pull=collections.defaultdict(set, pull))
    return made


class Dress(unittest.TestCase):
    def test_a_second_segment_behind_may_push_what_the_first_one_cannot(self):
        s = space(['1100', '0110', '0011'], push={(0, 1): {1, 2}, (1, 2): {2}, (0, 2): {3}}, pull={(1, 0): {0}, (2, 0): {1}})
        (words, made), _ = s.dress([(0, None), (1, 0), (2, 1)])
        self.assertEqual(made[2, 2], ('push', 1))
        self.assertEqual(made[2, 3], ('push', 0))

    def test_nobody_pushes_the_root(self):
        s = space(['1100', '0110'], push={(0, 1): {1, 2}, (1, 0): {1}}, pull={(1, 0): {0}})
        self.assertIsNone(s.dress([(0, None), (1, 0)]))


if __name__ == '__main__':
    unittest.main()
