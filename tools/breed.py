"""Searches for graphs with light flyers, for any speed: always does the step with the highest score (see tools/next_step.py), and that is all that decides.

    python tools/breed.py EXE OUT MINUTES JOBS --speed MOVES/CYCLE [START..]

The steps: build a new design of some size, build a changed copy of a graph, or build a graph again, each with a few or many steps. START, if there are any: flyers, timing files (.t) or logs (.jsonl) whose graphs and builds are known from the beginning.
OUT/log.jsonl has all builds, OUT/flyers the light ones; the same command again goes on with them. --best PL: only what is below that counts, otherwise what is below the lightest flyer of this search."""
import argparse, collections, json, os, random, sys, threading, time
os.environ.setdefault('OPENBLAS_NUM_THREADS', '1')  # many threads for small sums only get in each other's way
import numpy as np
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import graphs, next_step

LADDER = [12_000 * 3 ** k for k in range(5)]  # steps; many more do not help (see CONSTRUCTOR.md)
FAILED = 99  # the level of a build that came to nothing


class Known:
    """A graph of the search."""

    def __init__(self, inner, belief):
        self.inner, self.belief, self.loads, self.busy = inner, belief, None, False

    def saw(self, loads, steps):
        if not loads:
            self.belief.middle += 3
            return
        self.belief.saw(loads, steps)
        if not self.loads or next_step.level(loads) < next_step.level(self.loads):
            self.loads = loads


class Search:
    def __init__(self, space, out, best, sizes, seed):
        self.space, self.out, self.goal, self.sizes = space, out, best, sizes
        self.rng, self.lock, self.learned = random.Random(seed), threading.Lock(), next_step.Learned()
        self.known, self.designs, self.best = {}, [], best or FAILED
        self.nothing = collections.Counter()  # how often in a row no new graph was found, per size or graph
        self.children, self.builds, self.times, self.thinking = [], [], [], []

    def put(self, kind, graph, middle, variance, loads, steps, seconds=None, thinking=None, parent=None):
        """One build and what it teaches. middle, variance: what was expected of the graph before its first build; parent: the level of its parent."""
        key = graphs.text(graph)
        if key not in self.known:
            inner = self.space.inner(graph)
            if not inner:
                return
            self.known[key] = Known(inner, next_step.Graph(self.learned, middle, variance, len(inner[0])))
        one, now = self.known[key], next_step.level(loads) - self.learned.lighter(steps) if loads else FAILED
        if parent is not None and not one.belief.builds:
            self.children.append(now - parent)
        if kind == 'design' and not one.belief.builds:
            self.designs.append((len(graph[0]), now))
        if one.belief.builds and loads:
            self.builds.append((now - one.belief.middle, one.belief.variance))
        if seconds:
            self.times.append((steps, len(graph[0]), seconds))
            self.thinking += [thinking] if kind != 'again' else []
        one.saw(loads, steps)
        if loads and not self.goal:
            self.best = min(self.best, next_step.level(loads))
        if len(self.times) % 20 == 5:
            self.learned = next_step.Learned().here(self.children, self.builds, self.times, self.thinking)
            for k in self.known.values():
                k.belief.learned = self.learned

    def fresh(self, size):
        """What to expect of a new design of this size: as the others of about this size, and less sure if there were few."""
        seen = np.array([(n, y) for n, y in self.designs if y < FAILED], float).reshape(-1, 2)
        if not len(seen):
            return next_step.Graph(self.learned, 0.0, 4.0, size)
        near = np.exp(-((seen[:, 0] - size) / 2) ** 2 / 2)
        middle = float((near @ seen[:, 1] + 2 * np.median(seen[:, 1])) / (near.sum() + 2))
        lighter = near * (seen[:, 1] < middle)  # only how far they are off to this side matters
        spread = float(lighter @ (seen[:, 1] - middle) ** 2 + 0.5) / (lighter.sum() + 1) - self.learned.luck ** 2
        return next_step.Graph(self.learned, middle, max(0.2 ** 2, spread) + 0.5 / (near.sum() + 1), size)

    def choose(self, left):
        """(score, kind, steps, graph or size) of the best step that can be done in the time that is left."""
        options = [(self.fresh(size), 'design', size) for size in self.sizes]
        for k in self.known.values():
            options.append((k.belief.child(), 'child', k))
            if not k.busy:
                options.append((k.belief, 'again', k))
        always, pace = self.learned.seconds
        ladder = [s for s in LADDER if always + pace * s * 20 / 1e6 < left] or LADDER[:1]
        score, steps = next_step.scores([o[0] for o in options], self.best, ladder)
        score /= [1 + self.nothing[o[1:]] for o in options]
        best = int(score.argmax())
        return float(score[best]), options[best][1], int(steps[best]), options[best][2]

    def make(self, kind, what, rng):
        """The graph to build for a step, with what is expected of it: (graph, middle, variance), or None if nothing new was found."""
        if kind == 'again':
            return self.space.graph(what.inner), what.belief.middle, what.belief.variance
        if kind == 'design':
            found = [d for d in (self.space.design(what, rng) for _ in range(300)) if d]
            belief = self.fresh(what)
            tries = sorted(found, key=lambda d: d[1])[:3]
        else:
            belief = what.belief.child()
            tries = [(c, 0) for c in (self.space.child(what.inner, rng, what.loads) for _ in range(60)) if c]
        new = {}
        for inner, _ in tries:
            graph = self.space.graph(inner)
            if graphs.text(graph) not in self.known and graphs.whole(graph):
                new[graphs.text(graph)] = graph
            if len(new) == 4:
                break
        said = [(next_step.level(loads), t) for t, loads in ((t, graphs.loads_of(self.space.exe, g)) for t, g in new.items()) if loads]
        return (new[min(said)[1]], belief.middle, belief.variance) if said else None

    def work(self, number, end):
        while (left := end - time.time()) > 5:
            with self.lock:
                score, kind, steps, what = self.choose(left)
                rng = random.Random(self.rng.random())
                if kind == 'again':
                    what.busy = True
            began = time.time()
            made = self.make(kind, what, rng)
            self.nothing[kind, what] = 0 if made else self.nothing[kind, what] + 1
            if not made:
                continue
            graph, middle, variance = made
            parent = what.belief.middle if kind == 'child' else None
            name, seed = f'{number}_{int(began * 100)}', rng.randrange(10 ** 6)
            path = os.path.join(self.out, 'flyers', name)
            thinking, began = time.time() - began, time.time()
            loads = graphs.build(self.space.exe, graph, steps, seed, path)
            seconds = time.time() - began
            level = next_step.level(loads) if loads else FAILED
            with self.lock:
                lightest = min((next_step.level(k.loads) for k in self.known.values() if k.loads), default=FAILED)
                keep = loads and level <= lightest + .25
                if not keep and os.path.exists(path + '.flyer'):
                    os.remove(path + '.flyer')
                if loads and level < lightest:
                    print(f'{(end - time.time()) / 60:.1f} min left: PL{max(loads)} {level:.2f} {kind}, {steps} steps, {len(loads)} segments:', *sorted(loads, reverse=True), name, flush=True)
                row = dict(name=kind, moves=self.space.m, cycle=self.space.cycle, seed=seed, steps=steps, loads=loads, seconds=round(seconds, 2), thinking=round(thinking, 2), score=score, best=self.best, middle=middle, variance=variance, parent=parent, flyer=name + '.flyer' if keep else None, text=graphs.text(graph))
                with open(os.path.join(self.out, 'log.jsonl'), 'a') as log:
                    log.write(json.dumps(row) + '\n')
                self.put(kind, graph, middle, variance, loads, steps, seconds, thinking, parent)
                if kind == 'again':
                    what.busy = False

    def start(self, path):
        """Flyers, timing files and logs of anybody."""
        rows = graphs.rows_of(path) if path.endswith('.jsonl') else [None]
        for row in rows:
            if row is None:
                graph, loads = (graphs.parse(open(path).read()), None) if path.endswith('.t') else graphs.look(self.space.exe, path)
                kind, middle, variance, steps, seconds = 'start', 0.0, 4.0, LADDER[-1], None
                if not loads:
                    middle = self.fresh(len(graph[0])).middle
            else:
                graph, loads, steps, seconds = graphs.parse(row['text']), row['loads'], row.get('steps') or next_step.REFERENCE, row.get('seconds')
                kind, middle, variance = row['name'], row.get('middle', next_step.level(loads) if loads else FAILED), row.get('variance', 0.5)
            if len(graph[0][0]) != self.space.cycle or graph[0][0].count('1') != self.space.m:
                sys.exit(f'{path} has another speed')
            if loads or row:
                self.put(kind, graph, middle, variance, loads, steps, seconds, row and row.get('thinking', 0), row and row.get('parent'))
            else:
                self.known[graphs.text(graph)] = Known(self.space.inner(graph), next_step.Graph(self.learned, middle, variance, len(graph[0])))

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
    arg.add_argument('--sizes', default='6-30', help='of new designs')
    arg.add_argument('--best', type=int, default=0)
    arg.add_argument('--rests', type=int, default=2)
    arg.add_argument('--seed', type=int, default=1)
    o = arg.parse_args()
    end = time.time() + 60 * o.minutes
    os.makedirs(os.path.join(o.out, 'flyers'), exist_ok=True)
    moves, cycle = map(int, o.speed.split('/'))
    first, last = map(int, o.sizes.split('-'))
    log = os.path.join(o.out, 'log.jsonl')
    search = Search(graphs.Space(os.path.abspath(o.exe), moves, cycle, o.rests), o.out, o.best, range(first, last + 1), o.seed + len(graphs.rows_of(log)))
    for path in (*o.start, log):
        if path != log or os.path.exists(log):
            search.start(path)
    print(len(search.known), 'graphs known,', 'best', search.best, flush=True)
    threads = [threading.Thread(target=search.work, args=(n, end)) for n in range(o.jobs)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    search.show()


if __name__ == '__main__':
    main()
