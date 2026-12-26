"""The one score for searches: what to do next with graphs, for any speed, size and push limit.

    score = how much PL per second a step is expected to gain below the best flyer so far

A PL counts with its fraction (`level`), so that fewer blocks too many are worth something before the next PL is there. Always do the step with the highest score; `tools/breed.py` is such a search. Other numbers (`graph-construct close`, the loads) are for people to look at, not to choose by.

What is known of a graph is its *level*: the push limit, with a fraction, that a build of `REFERENCE` steps gives in the middle (`level` says what one flyer has). Builds of the same graph differ by luck, longer ones are lighter by a curve that is much the same for all graphs, and a changed copy of a graph is mostly
somewhat heavier than that. All of this is normal distributions, so every build makes the level of its graph better known (`Graph.saw`), and that says how likely every PL is after so many steps. A short build is worth something even if it cannot be a record itself: it tells whether a long one pays (`scores`).
The numbers in `Learned` come from real builds: `python tools/next_step.py LOG..` learns them again and tests them on speeds that they were not learned from. How it came about: flyers/WIP/experiments/next_step_20261225/NOTES.md."""
import collections, dataclasses, json, math, sys
import numpy as np

REFERENCE = 25_000  # steps, counted for a flyer of 10 segments as `graph-construct` does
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
    """What was learned from many graphs (see `learn`)."""
    curve: tuple = (-0.118, -0.0095)  # the level after more steps: per log of the steps, and per its square
    luck: float = 0.36  # how much builds of one graph differ
    own: float = 0.11  # how much graphs differ in what more steps give them, from about 8 times the steps on
    child: tuple = (0.75, 0.42)  # how much heavier a changed copy is than its parent, and how much that differs
    seconds: tuple = (1.5, 8.0)  # what a build takes: always, and per million steps of all segments together
    think: float = 1.0  # seconds to find a new graph

    def lighter(self, steps):
        x = np.log(np.asarray(steps, float) / REFERENCE)
        return self.curve[0] * x + self.curve[1] * x * np.abs(x)

    def noise(self, steps):
        """The variance of one build around the level of its graph."""
        return self.luck ** 2 + (self.own * np.minimum(1, np.abs(np.log(np.asarray(steps, float) / REFERENCE)) / 2)) ** 2

    def here(self, children, builds, times, thinking):
        """The same with what a search saw itself; what was known before counts as much as 20 of each. All levels are for REFERENCE steps.
        children: how much heavier the first build of each was than its parent (a lot if it came to nothing). builds: how much heavier others were than expected, with the variance of what was expected. times: (steps, size, seconds) of builds. thinking: seconds before the first build of a graph."""
        new = dataclasses.replace(self)
        sure = lambda n: n / (n + 20)
        if len(builds) >= 5:
            off, variance = np.array(builds, float).T
            luck = math.sqrt(max(0.1 ** 2, lighter_half(off)[1] ** 2 - float(np.median(variance))))
            new.luck += sure(len(builds)) * (luck - self.luck)
        if len(children) >= 5:
            middle, spread = lighter_half(children)
            spread = math.sqrt(max(0.1 ** 2, spread ** 2 - new.luck ** 2))
            new.child = tuple(old + sure(len(children)) * (seen - old) for seen, old in zip((middle, spread), self.child))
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


def lighter_half(values):
    """(middle, spread) by the lighter ones only: how far the heavy ones are off says nothing about how light one may get."""
    middle, low = np.quantile(values, (0.5, 0.1))
    return float(middle), float(middle - low) / 1.28


class Graph:
    """The level of a graph, as far as it is known. `middle` and `variance` before anything was built."""

    def __init__(self, learned, middle, variance, size):
        self.learned, self.middle, self.variance, self.size, self.builds = learned, middle, variance, size, 0

    def saw(self, loads, steps):
        """A build of so many steps gave a flyer with these loads."""
        noise = self.learned.noise(steps)
        share = self.variance / (self.variance + noise)
        self.middle += float(share * (level(loads) - self.learned.lighter(steps) - self.middle))
        self.variance *= float(1 - share)
        self.builds += 1

    def child(self):
        """A changed copy that was not made yet."""
        heavier, differs = self.learned.child
        return Graph(self.learned, self.middle + heavier, self.variance + differs ** 2, self.size)

    def chance(self, steps, limit):
        """That a build with so many steps ends at this level or lighter."""
        return float(below(limit, self.middle + self.learned.lighter(steps), math.sqrt(self.variance + self.learned.noise(steps))))


def gain(best, middle, spread):
    """How much PL below `best` a build is expected to end, 0 for those that do not get below."""
    z = (best - middle) / spread
    return np.maximum(0, spread * (z * normal(z) + np.exp(-z * z / 2) / math.sqrt(2 * math.pi)))


def scores(graphs, best, ladder):
    """For every graph (all with the same `learned`) the best that can be done with it now, for all numbers of steps in `ladder`: (PL per second, steps), as two arrays. best: the level of the best flyer.
    That is a build that may itself get below the best flyer, or a shorter one that shows whether a longer one is worth it. Its price is the PL per second at which both together just break even."""
    learned, ladder = graphs[0].learned, np.asarray(ladder, float)
    middle, variance, size, new = (np.array([getattr(g, name) for g in graphs], float)[:, None] for name in ('middle', 'variance', 'size', 'builds'))
    always, pace = learned.seconds
    seconds = always + pace * ladder * size / 1e6
    first = seconds + learned.think * (new == 0)
    noise, at = learned.noise(ladder), learned.lighter(ladder)
    now = gain(best, middle + at, np.sqrt(variance + noise))  # by graph and steps
    top = (now / first).argmax(1)
    rows = np.arange(len(graphs))
    found, steps = (now / first)[rows, top], ladder[top]
    for i in range(len(ladder) - 1):
        seen = variance + noise[i]
        after = middle + variance / np.sqrt(seen) * NODES  # by graph and outcome of the first build
        then = gain(best, after[:, :, None] + at[i + 1:], np.sqrt(variance * noise[i] / seen + noise[i + 1:])[:, None, :])
        low, high = found.copy(), (now[:, i] + then.max(2) @ WEIGHTS) / first[:, i] + 1e-300
        value = lambda price: now[:, i] + np.maximum(0, (then - price[:, None, None] * seconds[:, None, i + 1:]).max(2)) @ WEIGHTS - price * first[:, i]
        better = (high > low) & (value(low) > 0)
        for _ in range(25):
            price = (low + high) / 2
            pays = value(price) > 0
            low, high = np.where(pays, price, low), np.where(pays, high, price)
        found, steps = np.where(better, low, found), np.where(better, ladder[i], steps)
    return found, steps.astype(int)


def learn(builds):
    """`Learned` from builds: {graph: [(steps, loads)]}. How much heavier children are is not in there: a search learns that itself."""
    x_of = lambda steps: math.log(steps / REFERENCE)
    points = {g: [(x_of(s), level(l)) for s, l in rows] for g, rows in builds.items()}
    many = [p for p in points.values() if len({x for x, _ in p}) > 1]
    a, b = [], []
    for p in many:
        x, y = np.array(p).T
        terms = np.c_[x, x * np.abs(x)]
        a.append(terms - terms.mean(0))
        b.append(y - y.mean())
    a, b = np.concatenate(a), np.concatenate(b)
    curve = np.linalg.lstsq(a, b, rcond=None)[0]
    for _ in range(20):  # few builds that went quite wrong must not decide
        less = np.minimum(1, 0.6 / np.maximum(1e-9, np.abs(b - a @ curve)))[:, None]
        curve = np.linalg.solve((a * less).T @ a, (a * less).T @ b)
    apart, moved = [], []
    for p in points.values():
        same = collections.defaultdict(list)
        for x, y in p:
            same[x].append(y)
        for ys in same.values():
            apart += list((np.array(ys) - np.mean(ys)) * math.sqrt(len(ys) / (len(ys) - 1))) if len(ys) > 1 else []
    luck = float(np.sqrt(np.mean(np.clip(apart, -1.5, 1.5) ** 2)))
    for p in many:
        short, long = ([y - curve @ (x, x * abs(x)) for x, y in p if far(x)] for far in (lambda x: abs(x) < 1, lambda x: x >= 1.5))
        if short and long:
            moved.append((np.mean(long) - np.mean(short), luck ** 2 * (1 / len(short) + 1 / len(long))))
    own = math.sqrt(max(0.0, np.var(np.clip([m for m, _ in moved], -1.5, 1.5)) - np.mean([v for _, v in moved]))) if len(moved) > 5 else Learned.own
    return Learned(tuple(float(c) for c in curve), luck, own)


def main():
    """Learns from logs, and says how good the chances are for speeds that were left out."""
    builds, speed = collections.defaultdict(list), {}
    for path in sys.argv[1:]:
        for line in open(path):
            try:
                row = json.loads(line)
            except json.JSONDecodeError:  # the end of a log that is being written
                continue
            if row.get('loads') and row.get('steps') and row.get('text'):
                builds[row['text']].append((row['steps'], row['loads']))
                speed[row['text']] = round(10 * row['moves'] / row['cycle'], 2)
    print(len(builds), 'graphs,', sum(map(len, builds.values())), 'builds; learned from all:', learn(builds))
    said, came = [], []
    for v in sorted(set(speed.values())):
        learned = learn({g: b for g, b in builds.items() if speed[g] != v}) if len(set(speed.values())) > 1 else learn(builds)
        first = [level(rows[0][1]) - learned.lighter(rows[0][0]) for g, rows in builds.items() if speed[g] == v]
        middle, variance = float(np.median(first)), float(np.var(np.clip(first, np.median(first) - 2, np.median(first) + 2)))
        for g, rows in builds.items():
            least = min(s for s, _ in rows)
            short = [(s, l) for s, l in rows if s < 3 * least][:3]
            if speed[g] != v or len(short) == len(rows):
                continue
            graph, best = Graph(learned, middle, variance, 1), min(max(l) for _, l in short)
            for s, l in short:
                graph.saw(l, s)
            for s, l in rows:
                if s >= 3 * least:
                    said.append(graph.chance(s, best - 1))
                    came.append(max(l) < best)
    said, came = np.array(said), np.array(came)
    loss = lambda p: float(-np.mean(np.log2(np.clip(np.where(came, p, 1 - p), 1e-3, 1))))
    print(f'{len(said)} longer builds, chance to be a PL below the short ones of the same graph: loss {loss(said):.3f} bits, {loss(np.full(len(came), came.mean())):.3f} if it is always the same')
    for a, b in ((0, 0.05), (0.05, 0.15), (0.15, 0.3), (0.3, 0.5), (0.5, 0.75), (0.75, 1.01)):
        some = (said >= a) & (said < b)
        if some.any():
            print(f'  said {said[some].mean():.2f}, came {came[some].mean():.2f} ({some.sum()} builds)')


if __name__ == '__main__':
    main()
