"""Tries out the score without building anything: make_believe.py [WAY..] [--runs 6] [--minutes 50] [--jobs 6]
A world in which graphs have a level and builds differ around it, with the numbers of 7,400 real graphs (NOTES.md, 2026-12-26). `tools/breed.py` itself chooses the steps, only the builds are drawn at random and the clock is not real. So a way to choose can be compared with another in a minute, not in hours. What wins here still has to win with real builds.
WAY: a name in WAYS."""
import argparse, heapq, math, os, random, statistics as st, sys
from concurrent.futures import ProcessPoolExecutor
sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), *4 * ['..'], 'tools'))
import breed, next_step


def loads_for(y):
    """Loads with about this level."""
    pl = math.floor(y) + 1
    n = min(20, max(1, round(1 / (pl - y))))
    return [pl] * n + [pl - 1] * (24 - n) if n < 20 or pl - y > .05 else [pl] * 20


class Space:
    def inner(self, graph): return graph
    def graph(self, inner): return inner


class World:
    """Truth: the level of every graph."""
    curve = -0.19, 0.0  # 3.33 bps
    def __init__(self, seed, middle=17.0, spread=0.55, size=22):
        self.rng, self.level, self.about = random.Random(seed), {}, (middle, spread, size)
        self.truth = next_step.Learned(curve=self.curve, luck=0.34)
    def new(self, size, level):
        name = str(len(self.level)); self.level[name] = level
        return [name] * size, {}
    def design(self, size):
        middle, spread, best = self.about
        return self.new(size, middle + 0.006 * (size - best) ** 2 + self.rng.gauss(0, spread))
    def child(self, parent, size):
        x = self.rng.gauss(0, 1)  # to the light side less far than to the heavy one
        return self.new(size, self.level[parent] + 0.8 + x * (0.38 if x < 0 else 0.7))
    def build(self, graph, steps):
        x = self.rng.gauss(0, 1)
        return loads_for(self.level[graph[0][0]] + float(self.truth.lighter(steps, 20)) + x * self.truth.luck)
    def seconds(self, size, steps): return 1.5 + 22 * size * steps / 1e6


def run(job):
    way, seed, minutes, jobs = job
    WAYS[way]()
    world, end = World(seed), 60 * minutes
    search = breed.Search(Space(), '', seed)
    clock, busy, marks, best = 0.0, [], {}, 99.0
    n, steps_done = 0, {}
    while True:
        while len(busy) < jobs and end - clock > 5:
            _, kind, steps, what = search.choose(end - clock)
            parent = None
            if kind == 'design': b = search.fresh(what); graph = world.design(what); size = what
            elif kind == 'child': b = what.belief.child(); graph = world.child(what.inner[0][0], b.size); parent = breed.name_of(what.inner); size = b.size
            else: b = what.belief; graph = what.inner; size = b.size
            took = world.seconds(size, steps); n += 1
            heapq.heappush(busy, (clock + took + (kind != 'again') * 1.5, n, kind, graph, steps, took, parent)); steps_done[kind, steps] = steps_done.get((kind, steps), 0) + 1
        if not busy: break
        clock, _, kind, graph, steps, took, parent = heapq.heappop(busy)
        loads = world.build(graph, steps)
        if clock <= end: best = min(best, next_step.level(loads))
        search.put(dict(name=kind, steps=steps, loads=loads, size=len(graph[0]), seconds=took, thinking=1.5, graph=breed.name_of(graph), parent=parent, text=breed.graphs.text(graph)))
        for m in (0.2, 0.5, 1):
            if clock <= m * end * 1.0001: marks[m] = best
    return way, marks, steps_done, min(world.level.values())


def as_is(): pass
def no_guess(): next_step.Learned.guess = lambda self, rng: self
def steep(): World.curve = (-0.37, 0.0)  # 3.57 bps
def steep_no_guess(): steep(); no_guess()
def whole_pl(): next_step.gain = lambda best, middle, spread: sum(next_step.below(math.ceil(best + 1e-9) - k, middle, spread) for k in range(1, 5))  # only another PL counts
WAYS = dict(as_is=as_is, whole_pl=whole_pl, no_guess=no_guess, steep=steep, steep_no_guess=steep_no_guess)


def main():
    arg = argparse.ArgumentParser(); arg.add_argument('ways', nargs='*'); arg.add_argument('--runs', type=int, default=6); arg.add_argument('--minutes', type=float, default=50); arg.add_argument('--jobs', type=int, default=6); arg.add_argument('--at-once', type=int, default=4); o = arg.parse_args()
    ways = o.ways or list(WAYS)
    with ProcessPoolExecutor(o.at_once, max_tasks_per_child=1) as pool: got = list(pool.map(run, [(w, s, o.minutes, o.jobs) for s in range(o.runs) for w in ways]))
    for w in ways:
        mine = [g for g in got if g[0] == w]; total = {}
        for g in mine:
            for k, n in g[2].items(): total[k] = total.get(k, 0) + n / len(mine)
        print(f'{w:10}', ' '.join(f'{m * o.minutes:.0f} min: {st.mean(g[1][m] for g in mine):.2f}' for m in (0.2, 0.5, 1)), f'+- {(st.stdev(g[1][1] for g in mine) if len(mine) > 1 else 0) / len(mine) ** .5:.2f}, PL', sorted(math.floor(g[1][1]) + 1 for g in mine), 'lightest graph', round(st.mean(g[3] for g in mine), 2), '|', ', '.join(f'{total[k]:.0f} {k[0]} {k[1] // 1000}k' for k in sorted(total)))
if __name__ == '__main__': main()
