"""The one score for searches: what to do next with graphs, for any speed, size and push limit.

    score = how much PL per second a step is expected to gain below the best flyer so far (seconds of a flyer of usual size, so that size never counts against a graph)

A PL counts with its fraction (`level`), so that fewer blocks too many are worth something before the next PL is there. Always do the step with the highest score; `tools/breed.py` is such a search. Other numbers (`graph-construct close`, the loads) are for people to look at, not to choose by.

What is known of a graph is its *level*: the push limit, with a fraction, that a build of `REFERENCE` steps gives in the middle (`level` says what one flyer has). Builds of the same graph differ by luck, longer ones are lighter by a curve that is much the same for all graphs of a speed, and a changed copy of a graph is mostly
somewhat heavier than that. All of this is normal distributions, so every build makes the level of its graph better known (`Graph.saw`), and that says how likely every PL is after so many steps. A short build is worth something even if it cannot be a record itself: it tells whether a long one pays (`scores`).
The numbers in `Learned` come from real builds: `python tools/next_step.py LOG..` learns them again and tests them on graphs that they were not learned from. How it came about: flyers/WIP/experiments/next_step_20261225/NOTES.md."""
import collections, dataclasses, itertools, math, os, random, sys
os.environ.setdefault('OPENBLAS_NUM_THREADS', '1')  # many threads for small sums only get in each other's way
import numpy as np
from scipy.optimize import minimize
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import graphs

REFERENCE = 12_000  # steps, the fewest that are worth it, counted for a flyer of 10 segments as `graph-construct` does
USUAL = 20  # segments
NODES, WEIGHTS = np.polynomial.hermite_e.hermegauss(11)
WEIGHTS = WEIGHTS / WEIGHTS.sum()


def level(loads):
    """The PL of a flyer with a fraction: at that limit just one block would be too many. PL15 is always from 14 to 15, whatever the size: 15 in two segments is 14.5, in five 14.8. Segments below do not count, and it is no mean of the segments (see CLAUDE.md)."""
    heavy = sorted(loads, reverse=True)
    total = 0
    for n, load in enumerate(heavy, 1):
        total += load
        at = (total - 1) / n  # the first n are above this limit, if the next one is not
        if n == len(heavy) or heavy[n] <= at:
            return at


def below(limit, middle, spread):
    """The chance that a build ends below this level."""
    return normal((limit - middle) / spread)


def normal(z):
    """The share of a normal distribution below z, right to 1e-7 (Abramowitz and Stegun 26.2.17): numpy has none."""
    t = 1 / (1 + 0.2316419 * np.abs(z))
    tail = np.exp(-z * z / 2) / math.sqrt(2 * math.pi) * t * (0.319381530 + t * (-0.356563782 + t * (1.781477937 + t * (-1.821255978 + t * 1.330274429))))
    return np.where(z >= 0, 1 - tail, tail)


@dataclasses.dataclass
class Learned:
    """What is known of all graphs of a search. The numbers here are the middle of 3, 3.33 and 3.57 bps; they differ much from speed to speed, so a search begins with them and learns its own (`here`)."""
    curve: tuple = (-0.2, 0.0)  # the level after more steps: per log of the steps, and per its square
    unsure: float = 0.15  # how far off the first number of the curve may be
    large: float = 0.0  # what is added to the curve per log of the steps for e times as many segments: large flyers gain more, never less
    luck: float = 0.35  # how much builds of one graph differ
    own: float = 0.15  # how much graphs differ in what more steps give them, from about 8 times the steps on
    child: tuple = (0.75, 0.42)  # how much heavier a changed copy is than its parent, and how much that differs
    child_unsure: float = 0.2  # how far off the first of these may be: it is 0.6 to 0.85 at different speeds, and differs by family
    seconds: tuple = (1.5, 8.0)  # what a build takes: always, and per million steps of all segments together
    think: float = 1.0  # seconds to find a new graph

    def lighter(self, steps, size):
        x, (a, b) = np.log(np.asarray(steps, float) / REFERENCE), self.curve
        a = np.minimum(-0.01, a + self.large * np.log(np.asarray(size, float) / USUAL))
        x = np.minimum(x, -a / (2 * b)) if b > 0 else x  # more steps are never worse
        return a * x + b * x * np.abs(x)

    def noise(self, steps):
        """The variance of one build around the level of its graph."""
        return self.luck ** 2 + (self.own * np.minimum(1, np.abs(np.log(np.asarray(steps, float) / REFERENCE)) / 2)) ** 2

    def here(self, builds, children, times, thinking):
        """The same with what a search saw itself; what was known before counts as much as 20 of each.
        builds: for every graph [(steps, level, size)], in order. children: how much heavier the first build of each was than its parent (a lot if it came to nothing). times: (steps, size, seconds) of builds. thinking: seconds before the first build of a graph."""
        new = self.from_builds(builds)
        if len(children) >= 5:
            middle, low = np.quantile(children, (0.5, 0.1))  # by the lighter half: how far the heavy ones are off says nothing about how light one may get
            spread = math.sqrt(max(0.1 ** 2, ((middle - low) / 1.28) ** 2 - new.luck ** 2))
            sure = len(children) / (len(children) + 20)
            new.child = tuple(float(old + sure * (seen - old)) for seen, old in zip((middle, spread), self.child))
            new.child_unsure = self.child_unsure * math.sqrt(1 - sure)
        if len(times) >= 5:
            steps, size, took = np.array(times, float).T
            amount, (always, pace) = steps * size / 1e6, self.seconds
            fast = float(np.median(took / (always + pace * amount)))  # this computer, as if all builds took so many times what was known
            amount, took = np.r_[amount, [0.0] * 5, [5.0] * 5], np.r_[took, [always * fast] * 5, [(always + 5 * pace) * fast] * 5]
            terms = np.c_[np.ones(len(took)), amount] / took[:, None]
            new.seconds = tuple(float(x) for x in np.maximum(0.05, np.linalg.lstsq(terms, np.ones(len(took)), rcond=None)[0]))
        if len(thinking) >= 5:
            new.think = float(np.mean(thinking))
        return new

    def from_builds(self, builds):
        """Curve, luck and own that make the builds likeliest, each one seen from those of the same graph before it. That order matters: the graphs that get long builds are those that were lucky with the short ones, so just comparing long with short makes the curve far too flat (it was, by a factor of 2 to 4)."""
        builds = sorted((b for b in builds if b), key=len, reverse=True)
        if not any(len(b) > 1 for b in builds):
            return dataclasses.replace(self)
        steps, seen, size = (np.full((len(builds), len(builds[0])), np.nan) for _ in range(3))
        for i, b in enumerate(builds):
            steps[i, :len(b)], seen[i, :len(b)], size[i, :len(b)] = np.array(b, float).T
        rounds = [int(n) for n in (~np.isnan(seen)).sum(0)]
        first = np.zeros(len(builds))  # what is usual for a first build with so many steps: those that begin with many may be other graphs than those that begin with few
        for s in set(steps[:, 0]):
            first[steps[:, 0] == s] = np.median(seen[steps[:, 0] == s, 0])
        before = np.array([*self.curve, self.large, math.log(self.luck), math.log(self.own), math.log(0.7)])
        doubt = np.array([self.unsure, 0.05, 0.2, 0.4, 0.5, 0.5])

        def with_(p):
            return dataclasses.replace(self, curve=(float(min(-0.01, p[0])), float(p[1])), large=float(min(0, p[2])), luck=math.exp(p[3]), own=math.exp(p[4]))

        def unlikely(p):
            learned = with_(p)
            shift, noise = learned.lighter(steps, size), learned.noise(steps)
            middle, variance = first - shift[:, 0], np.full(len(builds), math.exp(2 * p[5]))
            total = float((((p - before) / doubt) ** 2).sum() / 2)
            for k, n in enumerate(rounds):
                spread = variance[:n] + noise[:n, k]
                off = seen[:n, k] - shift[:n, k] - middle[:n]
                total += float((np.log(spread) + np.minimum(off * off / spread, 9)).sum() / 2)  # a build that went quite wrong must not decide
                share = variance[:n] / spread
                middle[:n] += share * off
                variance[:n] *= 1 - share
            return total

        found = minimize(unlikely, before, method='BFGS', options=dict(maxiter=40)).x
        step = np.diag(doubt / 20)
        bent = np.array([[unlikely(found + i + j) - unlikely(found + i - j) - unlikely(found - i + j) + unlikely(found - i - j) for j in step] for i in step]) / (4 * np.outer(doubt / 20, doubt / 20))
        spread = np.linalg.pinv(bent)[0, 0]  # of the first number of the curve, whatever the others are
        return dataclasses.replace(with_(found), unsure=min(self.unsure, math.sqrt(spread)) if spread > 0 else self.unsure)

    def guess(self, rng):
        """One of the worlds that are possible: with another curve and other children. A search that uses another one for every step tries long builds and children now and then for as long as it does not know what they give, and stops that by itself when it does."""
        return dataclasses.replace(self, curve=(min(-0.01, rng.gauss(self.curve[0], self.unsure)), self.curve[1]), child=(rng.gauss(self.child[0], self.child_unsure), self.child[1]))


class Graph:
    """The level of a graph, as far as it is known. `middle` and `variance` before anything was built."""

    def __init__(self, learned, middle, variance, size):
        self.learned, self.middle, self.variance, self.size, self.builds = learned, middle, variance, size, 0

    def saw(self, y, steps):
        """A build of so many steps gave a flyer of this level."""
        noise = self.learned.noise(steps)
        share = self.variance / (self.variance + noise)
        self.middle += float(share * (y - self.learned.lighter(steps, self.size) - self.middle))
        self.variance *= float(1 - share)
        self.builds += 1

    def child(self, learned=None):
        """A changed copy that was not made yet."""
        heavier, differs = (learned or self.learned).child
        return Graph(self.learned, self.middle + heavier, self.variance + differs ** 2, self.size)

    def chance(self, steps, limit):
        """That a build with so many steps ends at this level or lighter."""
        return float(below(limit, self.middle + self.learned.lighter(steps, self.size), math.sqrt(self.variance + self.learned.noise(steps))))


def gain(best, middle, spread):
    """How much PL below `best` a build is expected to end, 0 for those that do not get below."""
    z = (best - middle) / spread
    return np.maximum(0, spread * (z * normal(z) + np.exp(-z * z / 2) / math.sqrt(2 * math.pi)))


def scores(known, best, ladder, left=math.inf, learned=None):
    """For every graph (all with the same `learned`, if none is given) the best that can be done with it now, for all numbers of steps in `ladder`: (PL per second, steps), as two arrays. best: the level of the best flyer. What takes more than the `left` seconds is worth nothing.
    That is a build that may itself get below the best flyer, or a shorter one that shows whether a longer one is worth it. Its price is the PL per second at which both together just break even."""
    learned, ladder = learned or known[0].learned, np.asarray(ladder, float)
    middle, variance, size, new = (np.array([getattr(g, name) for g in known], float)[:, None] for name in ('middle', 'variance', 'size', 'builds'))
    always, pace = learned.seconds
    seconds = always + pace * ladder * USUAL / 1e6 * np.ones_like(size)  # as if all were of the same size: that large ones take longer must not count against them, as they are where the lightest ones are likely to be
    first = seconds + learned.think * (new == 0)
    noise, at = learned.noise(ladder), learned.lighter(ladder, size)  # at: by graph and steps
    done = learned.think * (new == 0) + always + pace * ladder * size / 1e6 < left
    now = done * gain(best, middle + at, np.sqrt(variance + noise))  # by graph and steps
    top = (now / first).argmax(1)
    rows = np.arange(len(known))
    found, steps = (now / first)[rows, top], ladder[top]
    for i in range(len(ladder) - 1):
        seen = variance + noise[i]
        after = middle + variance / np.sqrt(seen) * NODES  # by graph and outcome of the first build
        then = done[:, None, i + 1:] * gain(best, after[:, :, None] + at[:, None, i + 1:], np.sqrt(variance * noise[i] / seen + noise[i + 1:])[:, None, :])
        low, high = found.copy(), (now[:, i] + then.max(2) @ WEIGHTS) / first[:, i] + 1e-300
        value = lambda price: now[:, i] + np.maximum(0, (then - price[:, None, None] * seconds[:, None, i + 1:]).max(2)) @ WEIGHTS - price * first[:, i]
        better = (high > low) & (value(low) > 0)
        for _ in range(25):
            price = (low + high) / 2
            pays = value(price) > 0
            low, high = np.where(pays, price, low), np.where(pays, high, price)
        found, steps = np.where(better, low, found), np.where(better, ladder[i], steps)
    return found, steps.astype(int)


def main():
    """Learns from logs, for every speed, and says how good the chances are for graphs that it did not learn from."""
    found = collections.defaultdict(lambda: collections.defaultdict(list))
    for path in sys.argv[1:]:
        for row in graphs.rows_of(path):
            if row.get('loads') and row.get('steps') and row.get('text') and row.get('cycle'):
                found[row['moves'], row['cycle']][row['text']].append((row['steps'], level(row['loads']), len(row['loads']), max(row['loads'])))
    said, came = [], []
    for (moves, cycle), builds in sorted(found.items()):
        print(f'{moves}/{cycle}: {len(builds)} graphs, {sum(map(len, builds.values()))} builds;', Learned().from_builds([[x[:3] for x in b] for b in builds.values()]))
        names = sorted(builds)
        random.Random(1).shuffle(names)
        for part in range(2):
            others = [[x[:3] for x in builds[g]] for g in names[1 - part::2]]
            learned = Learned().from_builds(others)
            first = [b[0][1] - learned.lighter(b[0][0], b[0][2]) for b in others]
            middle, variance = float(np.median(first)), float(np.var(np.clip(first, np.median(first) - 2, np.median(first) + 2)))
            for g in names[part::2]:
                least = min(s for s, *_ in builds[g])
                short, long = ([b for b in builds[g] if (b[0] >= 3 * least) == far] for far in (False, True))
                graph, best = Graph(learned, middle, variance, short[0][2]), min(pl for *_, pl in short)
                for steps, y, *_ in short:
                    graph.saw(y, steps)
                for steps, *_, pl in long:
                    said.append(graph.chance(steps, best - 1))
                    came.append(pl < best)
    said, came = np.array(said), np.array(came)
    loss = lambda p: float(-np.mean(np.log2(np.clip(np.where(came, p, 1 - p), 1e-3, 1))))
    print(f'{len(said)} longer builds, chance to be a PL below the short ones of the same graph: loss {loss(said):.3f} bits, {loss(np.full(len(came), came.mean())):.3f} if it is always the same')
    for a, b in itertools.pairwise((0, 0.05, 0.15, 0.3, 0.5, 0.75, 1.01)):
        some = (said >= a) & (said < b)
        if some.any():
            print(f'  said {said[some].mean():.2f}, came {came[some].mean():.2f} ({some.sum()} builds)')


if __name__ == '__main__':
    main()
