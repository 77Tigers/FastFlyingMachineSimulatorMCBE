import collections
import os
import random
import subprocess
import sys
import tempfile
import unittest
import unittest.mock
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1] / 'tools'))
import graphs


def space(words, push, pull, bumps=(), pairs=()):
    """A Space with these words and these tables {(source, victim): ticks}, without asking the builder for them."""
    made = object.__new__(graphs.Space)
    made.words, made.m, made.cycle = words, words[0].count('1'), len(words[0])
    made.number, made.plain = {w: i for i, w in enumerate(words)}, list(range(len(words)))
    made.by = dict(push=collections.defaultdict(set, push), pull=collections.defaultdict(set, pull))
    made.bumps = collections.defaultdict(list, bumps)
    made.pairs = collections.defaultdict(list, pairs)
    return made


def clock():
    """Four segments' worth of start times, 2 ticks apart: whoever starts 2 ticks earlier or later can push or pull all moves."""
    words = ['11000000', '00110000', '00001100', '00000011']
    moves = lambda i: {t for t, c in enumerate(words[i]) if c == '1'}
    links = {(s, v): moves(v) for s in range(4) for v in range(4) if (s - v) % 4 in (1, 3)}
    return space(words, links, links)


class Dress(unittest.TestCase):
    def test_a_second_segment_behind_may_push_what_the_first_one_cannot(self):
        s = space(['1100', '0110', '0011'], push={(0, 1): {1, 2}, (1, 2): {2}, (0, 2): {3}}, pull={(1, 0): {0}, (2, 0): {1}})
        (words, made), _ = s.dress([(0, None), (1, 0), (2, 1)])
        self.assertEqual(made[2, 2], ('push', (0, 1)))
        self.assertEqual(made[2, 3], ('push', (0, 0)))

    def test_nobody_pushes_the_root(self):
        s = space(['1100', '0110'], push={(0, 1): {1, 2}, (1, 0): {1}}, pull={(1, 0): {0}})
        self.assertIsNone(s.dress([(0, None), (1, 0)]))


class Bumps(unittest.TestCase):
    def test_a_block_pushes_all_the_moves_that_it_can_or_none(self):
        s, rng, seen = space(['1010', '0101'], push={}, pull={(0, 1): {1}}, bumps={(0, 0): [{0, 2}]}), random.Random(1), 0
        now = [0, 0, 1], {(0, 0): ('pull', 2), (0, 2): ('pull', 2), (1, 0): ('pull', 2), (1, 2): ('pull', 2), (2, 1): ('pull', 0), (2, 3): ('pull', 0)}
        for _ in range(300):
            if new := s.child(now, rng, None):
                pushed = {v: {t for (x, t), (kind, _) in new[1].items() if x == v and kind == 'push'} for v in range(len(new[0]))}
                self.assertTrue(all(ticks in (set(), {0, 2}) for ticks in pushed.values()))
                seen += any(pushed.values())
                if any(pushed.values()):
                    self.assertEqual(s.graph(new)[1][next((v, 'push', new[1][v, 0][1]) for v in pushed if pushed[v])], 2)
        self.assertGreater(seen, 10)


class Pairs(unittest.TestCase):
    """Segment 0 gets both of its moves from two segments that move alike, and only as a pair."""
    def setUp(self):
        self.space = space(['1010', '0101'], push={(0, 1): {1, 3}}, pull={}, pairs={0: [('pull', 1, (0, 2))]})

    def test_the_two_moves_of_a_pair_come_from_two_segments(self):
        arrows = {(1, 'push', 0): 2, (2, 'push', 0): 2}
        _, made = self.space.inner((['1010', '0101', '0101'], {(0, 'pull', 1): 1, (0, 'pull', 2): 1, **arrows}))
        self.assertEqual({made[0, 0], made[0, 2]}, {('pull', 1), ('pull', 2)})
        self.assertIsNone(self.space.inner((['1010', '0101', '0101'], {(0, 'pull', 1): 2, **arrows})))

    def test_a_root_can_be_pulled_by_a_pair(self):
        (_, made), _ = self.space.dress([(0, None), (1, 0), (1, 0)])
        self.assertEqual({made[0, 0], made[0, 2]}, {('pull', (0, 1)), ('pull', (0, 2))})


class Copies(unittest.TestCase):
    def setUp(self):
        self.space = clock()
        # Two pairs, half a cycle apart: 1 is pushed by 0, and 0 is pulled by the 1 of the other pair.
        self.unit = [0, 1], {(0, 0): ('pull', (1, 1)), (0, 1): ('pull', (1, 1)), (1, 2): ('push', (0, 0)), (1, 3): ('push', (0, 0))}

    def test_there_and_back(self):
        whole = self.space.unfold(2, 4, self.unit)
        self.assertEqual(whole[0], [0, 1, 2, 3])
        self.assertEqual(whole[1][0, 0], ('pull', 3))
        self.assertEqual(whole[1][2, 4], ('pull', 1))
        self.assertEqual(self.space.fold(whole), (2, 4, self.unit))
        self.assertEqual(self.space.inner(self.space.graph(whole)), whole)

    def test_one_change_and_it_is_no_longer_two_copies(self):
        words, made = self.space.unfold(2, 4, self.unit)
        made[0, 0] = 'pull', 1
        self.assertEqual(self.space.fold((words, made))[:2], (1, 0))

    def test_changes_and_designs_keep_the_rules(self):
        s, rng, alike = self.space, random.Random(1), 0
        now = s.unfold(2, 4, self.unit)
        for _ in range(300):
            new = s.child(now, rng, [3, 2] * (len(now[0]) // 2)) or now
            self.assertEqual(set(new[1]), {(v, t) for v, w in enumerate(new[0]) for t in s.moves(w)})
            self.assertTrue(all(t in s.by[kind][new[0][m], new[0][v]] for (v, t), (kind, m) in new[1].items()))
            alike += s.fold(new)[0] > 1
        self.assertGreater(alike, 200)
        for _ in range(300):
            if made := s.design(6, rng):
                self.assertEqual(set(made[0][1]), {(v, t) for v, w in enumerate(made[0][0]) for t in s.moves(w)})


class Open(unittest.TestCase):
    """`Builders` with a small program instead of `graph-construct`: seed 0 ends it, a build of seed 2 takes longer than that of seed 1."""
    PROGRAM = """
import sys, threading, time
def one(seed, out):
    time.sleep(seed / 5)
    print(out, [seed], sep='\\t', flush=True)
for line in sys.stdin:
    steps, seed, timing, out, old = line.rstrip('\\n').split('\\t')
    if seed == '0':
        break
    threading.Thread(target=one, args=(int(seed), out)).start()
"""

    def test_everybody_gets_his_own_answer_and_it_starts_anew_after_it_ended(self):
        start = subprocess.Popen
        graph = ['1010000', '0010100'], {(0, 'push', 1): 2, (1, 'push', 0): 2}
        with tempfile.TemporaryDirectory() as folder, unittest.mock.patch.object(graphs.subprocess, 'Popen', lambda args, **how: start([sys.executable, '-c', self.PROGRAM], **how)):
            builders = graphs.Builders('nothing', 2)
            with ThreadPoolExecutor(4) as pool:
                self.assertEqual(list(pool.map(lambda seed: builders.build(graph, 10, seed, os.path.join(folder, str(seed))), (3, 1, 2))), [[3], [1], [2]])
            self.assertIsNone(builders.build(graph, 10, 0, os.path.join(folder, '0')))
            self.assertEqual(builders.build(graph, 10, 1, os.path.join(folder, '1')), [1])
            with self.assertRaises(subprocess.TimeoutExpired):
                builders.build(graph, 10, 9, os.path.join(folder, '9'), seconds=0.1)
            builders.close()


class Estimates(unittest.TestCase):
    PROGRAM = "import sys\nfor line in sys.stdin:\n    if line == 'end\\n': print(sys.argv[1], flush=True)"

    def test_each_program_gives_its_own_answer(self):
        start, graph = subprocess.Popen, (['1010000', '0010100'], {(0, 'push', 1): 2, (1, 'push', 0): 2})
        with unittest.mock.patch.object(graphs.subprocess, 'Popen', lambda args, **how: start([sys.executable, '-c', self.PROGRAM, args[0]], **how)), unittest.mock.patch.object(graphs, 'open_ones', graphs.threading.local()):
            self.assertEqual([graphs.estimate(exe, graph) for exe in ('1', '2', '1')], [1, 2, 1])
            for program in vars(graphs.open_ones).values():
                program.communicate()


if __name__ == '__main__':
    unittest.main()
