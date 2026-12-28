"""Searches for graphs with light flyers, for any speed: always does the step with the highest score (see tools/next_step.py), and that is all that decides.

    python tools/breed.py EXE OUT MINUTES JOBS --speed MOVES/CYCLE [START..]

The steps: build a new design of some size, build a changed copy of a graph, or build a graph again, each with a few or many steps. START, if there are any: flyers, timing files (.t) or logs (.jsonl) whose graphs and builds are known from the beginning.
OUT/log.jsonl has all builds, OUT/flyers the light ones; the same command again goes on with them."""
import argparse, collections, hashlib, json, math, os, random, sys, threading, time
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import graphs, next_step
import numpy as np

FAILED = 99  # the level of a build that came to nothing
THINK = 0.25  # so much of the time that a build takes goes into choosing its graph


def name_of(graph):
    return hashlib.md5(graphs.text(graph).encode()).hexdigest()[:12]


class Known:
    """A graph of the search."""

    def __init__(self, inner, belief):
        self.inner, self.belief, self.loads, self.builds = inner, belief, None, []


class Search:
    """All that it knows follows from `rows`, the builds in order, and `learned`; when it learned something new it goes through them again (`again`)."""

    def __init__(self, space, out, seed):
        self.space, self.out = space, out
        self.rng, self.lock, self.rows = random.Random(seed), threading.Lock(), []
        self.nothing = collections.Counter()  # how often in a row no new graph was found, per size or graph
        self.known = {}  # by name
        self.again(next_step.Learned())

    def again(self, learned):
        before, self.known = self.known, {}
        self.learned, self.designs, self.children, self.best, self.next = learned, [], [], FAILED, len(self.rows) * 1.2 + 10
        for row in self.rows:
            self.see(row, before.get(row['graph']))
        for name, k in before.items():
            if name not in self.known:
                self.known[name] = k  # a start without a build
                k.belief.learned = learned

    def put(self, row):
        self.rows.append(row)
        self.see(row)
        if len(self.rows) >= self.next:
            done = [r for r in self.rows if r.get('seconds')]
            self.again(next_step.Learned().here([k.builds for k in self.known.values()], self.children, [(r['steps'], r['size'], r['seconds']) for r in done], [r['thinking'] for r in done if r['name'] != 'again']))

    def see(self, row, before=None):
        """What one build teaches."""
        steps, loads, parent = row['steps'], row['loads'], self.known.get(row.get('parent'))
        y = next_step.level(loads) if loads else FAILED
        now = y - float(self.learned.lighter(steps, row['size'])) if loads else FAILED
        if row['graph'] not in self.known:
            inner = before.inner if before else self.space.inner(graphs.parse(row['text']))
            if not inner:
                return
            self.known[row['graph']] = Known(inner, parent.belief.child() if parent else self.fresh(row['size']))
            if parent:
                self.children.append(now - parent.belief.middle)
            elif loads:
                self.designs.append((row['size'], now))
        one = self.known[row['graph']]
        if not loads:
            one.belief.middle += 3
            return
        one.belief.saw(y, steps)
        one.builds.append((steps, y, row['size']))
        self.best = min(self.best, y)
        if not one.loads or y < next_step.level(one.loads):
            one.loads = loads

    def fresh(self, size):
        """What to expect of a new design of this size: as the others of about this size, and less sure if there were few."""
        seen = np.array(self.designs, float).reshape(-1, 2)
        if not len(seen):
            return next_step.Graph(self.learned, 0.0, 4.0, size)
        near = np.exp(-(np.log(seen[:, 0] / size) / 0.25) ** 2 / 2)  # 60 segments are to 75 what 20 are to 25
        middle = float((near @ seen[:, 1] + 2 * np.median(seen[:, 1])) / (near.sum() + 2))
        lighter = near * (seen[:, 1] < middle)  # only how far they are off to this side matters
        spread = float(lighter @ (seen[:, 1] - middle) ** 2 + 0.5) / (lighter.sum() + 1) - self.learned.luck ** 2
        return next_step.Graph(self.learned, middle, max(0.2 ** 2, spread) + 0.5 / (near.sum() + 1), size)

    def choose(self, left):
        """(score, kind, steps, graph or size) of the best step that can be done in the time that is left."""
        guess = self.learned.guess(self.rng)
        sizes = sorted({max(2, round(next_step.USUAL * math.exp(self.rng.gauss(0, 0.6)))) for _ in range(40)})  # any size can come
        options = [(self.fresh(size), 'design', size) for size in sizes]
        for k in self.known.values():
            options += [(k.belief.child(guess), 'child', k), (k.belief, 'again', k)]
        always, pace = self.learned.seconds
        ladder = [next_step.REFERENCE]  # three times as many until the time is over
        while always + pace * ladder[-1] * 3 * next_step.USUAL / 1e6 < left:
            ladder.append(ladder[-1] * 3)
        score, steps = next_step.scores([o[0] for o in options], self.best, ladder, left, guess)
        score /= [1 + self.nothing[kind, what if kind == 'design' else name] for (_, kind, what), name in zip(options, [None] * len(sizes) + [name for name in self.known for _ in range(2)])]
        best = max(range(len(score)), key=lambda i: (score[i], self.rng.random()))
        return float(score[best]), options[best][1], int(steps[best]), options[best][2]

    def make(self, kind, what, steps, rng):
        """The graph to build for a step, or None if nothing new was found: of all that can be asked about in the time, the one with the least `burden` (see `Estimate::burden` in tools/src/construct/estimate.rs)."""
        if kind == 'again':
            return self.space.graph(what.inner)
        size = what if kind == 'design' else len(what.inner[0])
        always, pace = self.learned.seconds
        enough = time.time() + THINK * (always + pace * steps * size / 1e6)
        best, seen = (math.inf, None), set()
        for graph in map(self.space.graph, self.tries(kind, what, rng)):
            name = name_of(graph)
            if name not in seen and name not in self.known and graphs.whole(graph) and (said := graphs.estimate(self.space.exe, graph)):
                best = min(best, (said['burden'], graph), key=lambda one: one[0])
            seen.add(name)
            if time.time() > enough:
                break
        return best[1]

    def tries(self, kind, what, rng):
        """New graphs in their inner form, for as long as somebody asks, but it gives up where nothing comes."""
        if kind == 'design':
            yield from (d[0] for d in sorted((d for d in (self.space.design(what, rng) for _ in range(300)) if d), key=lambda d: d[1]))
        else:
            yield from (c for c in (self.space.child(what.inner, rng, what.loads) for _ in range(300)) if c)

    def work(self, number, end):
        while (left := end - time.time()) > 5:
            with self.lock:
                score, kind, steps, what = self.choose(left)
                rng, seed = random.Random(self.rng.random()), self.rng.randrange(10 ** 6)
                key = kind, what if kind == 'design' else name_of(self.space.graph(what.inner))
            began = time.time()
            graph = self.make(kind, what, steps, rng)
            with self.lock:
                self.nothing[key] = 0 if graph else self.nothing[key] + 1
            if not graph:
                continue
            thinking, began = time.time() - began, time.time()
            file = f'{number}_{int(began * 100)}'
            path = os.path.join(self.out, 'flyers', file)
            loads = graphs.build(self.space.exe, graph, steps, seed, path)
            row = dict(name=kind, moves=self.space.m, cycle=self.space.cycle, size=len(graph[0]), seed=seed, steps=steps, loads=loads, seconds=round(time.time() - began, 2), thinking=round(thinking, 2), score=score, graph=name_of(graph), parent=key[1] if kind == 'child' else None, flyer=None, text=graphs.text(graph))
            with self.lock:
                y = next_step.level(loads) if loads else FAILED
                if loads and y <= self.best + .25:
                    row['flyer'] = file + '.flyer'
                elif os.path.exists(path + '.flyer'):
                    os.remove(path + '.flyer')
                if y < self.best:
                    print(f'{(end - time.time()) / 60:.1f} min left: PL{max(loads)} {y:.2f} {kind}, {steps} steps, {len(loads)} segments:', *sorted(loads, reverse=True), file, flush=True)
                with open(os.path.join(self.out, 'log.jsonl'), 'a') as log:
                    log.write(json.dumps(row) + '\n')
                self.put(row)

    def start(self, path):
        """Flyers, timing files and logs of anybody."""
        if path.endswith('.jsonl'):
            rows = [r for r in graphs.rows_of(path) if r.get('steps') and r.get('text')]
        else:
            graph, loads = (graphs.parse(open(path).read()), None) if path.endswith('.t') else graphs.look(self.space.exe, path)
            rows = [dict(name='start', steps=3 ** 4 * next_step.REFERENCE, loads=loads, text=graphs.text(graph))]
        for row in rows:
            graph = graphs.parse(row['text'])
            if len(graph[0][0]) != self.space.cycle or graph[0][0].count('1') != self.space.m:
                sys.exit(f'{path} has another speed')
            row.update(graph=name_of(graph), size=len(graph[0]))
            if path.endswith('.t'):
                self.known[row['graph']] = Known(self.space.inner(graph), self.fresh(row['size']))
            else:
                self.put(row)

    def show(self):
        kinds = collections.Counter((r['name'], r['steps']) for r in graphs.rows_of(os.path.join(self.out, 'log.jsonl')))
        print(sum(kinds.values()), 'builds of', len(self.known), 'graphs:', ', '.join(f'{n}x {kind} {steps // 1000}k' for (kind, steps), n in sorted(kinds.items())))
        print('learned', self.learned)
        for k in sorted((k for k in self.known.values() if k.loads), key=lambda k: k.belief.middle)[:6]:
            print(f'level {k.belief.middle:.2f} +- {k.belief.variance ** .5:.2f}, {k.belief.size} segments, {k.belief.builds} builds; lightest PL{max(k.loads)}:', *sorted(k.loads, reverse=True))


def main():
    arg = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    arg.add_argument('exe')
    arg.add_argument('out')
    arg.add_argument('minutes', type=float)
    arg.add_argument('jobs', type=int)
    arg.add_argument('start', nargs='*')
    arg.add_argument('--speed', required=True, help='MOVES/CYCLE in ticks, 4/12 is 3.33 bps')
    arg.add_argument('--seed', type=int, default=1)
    o = arg.parse_args()
    end = time.time() + 60 * o.minutes
    os.makedirs(os.path.join(o.out, 'flyers'), exist_ok=True)
    moves, cycle = map(int, o.speed.split('/'))
    log = os.path.join(o.out, 'log.jsonl')
    search = Search(graphs.Space(os.path.abspath(o.exe), moves, cycle), o.out, o.seed + len(graphs.rows_of(log)))
    for path in (*o.start, log):
        if path != log or os.path.exists(log):
            search.start(path)
    print(len(search.known), 'graphs known,', 'best level', search.best, flush=True)
    threads = [threading.Thread(target=search.work, args=(n, end)) for n in range(o.jobs)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    search.show()


if __name__ == '__main__':
    main()
