"""Searches for graphs with light flyers, for any speed: always does the step with the highest score (see tools/next_step.py), and that is all that decides.

    python tools/breed.py EXE OUT MINUTES JOBS --speed MOVES/CYCLE [--up] [START..]

The steps: build a new design, build a changed copy of a graph, or build a graph again, each with a few or many steps; or go on from the blocks of a flyer that this search has built or was given (`on`), also with a changed graph (`change`), which takes far fewer steps. Designs come from walks on paper (`Walk`), which get a part of the time. START, if there are any: flyers, timing files (.t) or logs (.jsonl) whose graphs and builds are known from the beginning. A log has to be whole: the search also learns from it how much more steps help, and a selection of light builds teaches it that they do not (one search then did 742 short builds of 761).
OUT/log.jsonl has all builds, OUT/flyers the light ones; the same command again goes on with them."""
import argparse, collections, hashlib, json, math, os, random, subprocess, sys, threading, time
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import graphs, next_step
import numpy as np

FAILED = 99  # the level of a build that came to nothing
ONWARD = 'change', 'on'  # the steps that go on from the blocks of a flyer
THINK = 0.25  # so much of the time that a build takes goes into choosing which changed copy it is of
WALK = 0.25  # so much of all time goes into walks on paper, at the start in one go
HEAT = 0.05  # PL: how much heavier the next graph of a walk may be, about. With 0.2 or more it does not stay at the light ones
PATIENCE = 10_000  # a walk tries at least so many times to get lighter: about a minute, as most tries give no graph or one that it knows
DRAFTS = 30  # so many graphs of a walk are kept to build


def name_of(graph):
    return hashlib.md5(graphs.text(graph).encode()).hexdigest()[:12]


class Walk:
    """Goes from graph to changed graph on paper, mostly to lighter ones by `expected` (see `Estimate::expected` in tools/src/construct/estimate.rs): thousands of graphs in the time of a few builds. Only where a walk ends up are graphs worth building; random designs are 3 to 5 PL heavier."""

    def __init__(self, name, size):
        self.name, self.size = name, size  # of its first design, later any size can come
        self.now, self.lightest, self.asked, self.found = None, math.inf, 0, 0  # found: how many tries it had made when it came to the lightest
        self.seen = {}  # by name: what was said of it
        self.drafts = {}  # by name: (expected, graph, inner), the lightest ones that are not built
        self.off = []  # how much heavier its graphs were built than others that were expected to be the same

    def over(self):
        """Has it arrived: nothing lighter for as long as it took to get there?"""
        return self.asked > 2 * self.found + PATIENCE

    def go(self, search, rng, end):
        space = search.space
        while time.time() < end:
            if self.now is None or self.asked < 30:  # the lightest of some designs to begin with
                made = space.design(self.size, rng)
                inner = made and made[0]
            else:
                inner = space.child(self.now[1], rng, [round(load) for load in self.now[2]])
            self.asked += 1
            if not inner:
                continue
            graph = space.graph(inner)
            name = name_of(graph)
            if name not in self.seen:
                self.seen[name] = search.ask(graph)
            if not self.seen[name]:
                continue
            expected, loads = self.seen[name]
            heavier = expected - self.now[0] if self.now else 0
            if heavier <= 0 or self.asked >= 30 and rng.random() < math.exp(-heavier / HEAT):
                self.now = expected, inner, loads
                if expected < self.lightest - 1e-6:
                    self.lightest, self.found = expected, self.asked
                with search.lock:
                    if name not in search.known:
                        self.drafts[name] = expected, graph, inner
                        if len(self.drafts) > 2 * DRAFTS:
                            self.drafts = dict(sorted(self.drafts.items(), key=lambda one: one[1][0])[:DRAFTS])


class Known:
    """A graph of the search."""

    def __init__(self, name, inner, belief, expected=None):
        self.name, self.expected = name, expected
        self.inner, self.belief, self.loads, self.builds = inner, belief, None, []
        self.flyer, self.level = None, FAILED  # the lightest one that is kept, to go on from
        self.own, self.busy = {kind: [] for kind in ONWARD}, 0  # how much heavier the steps from it ended, and how many are under way


class Search:
    """All that it knows follows from `rows`, the builds in order, and `learned`; when it learned something new it goes through them again (`again`)."""

    def __init__(self, space, out, seed, usual=next_step.USUAL):
        self.space, self.out, self.usual = space, out, usual
        self.rng, self.lock, self.rows = random.Random(seed), threading.Lock(), []
        self.nothing = collections.Counter()  # how often in a row no new graph was found, per size or graph
        self.known = {}  # by name
        self.walks = {}  # by name, also those that are over
        self.again(next_step.Learned())

    def again(self, learned):
        before, self.known = self.known, {}
        self.onward = next_step.Onward()
        self.learned, self.papers, self.children, self.best, self.next = learned, [], [], FAILED, len(self.rows) * 1.2 + 10
        for walk in self.walks.values():
            walk.off = []
        for row in self.rows:
            self.see(row, before.get(row['graph']))
        for name in self.known.keys() & before.keys():
            self.known[name].busy = before[name].busy
        for name, k in before.items():
            if name not in self.known:
                self.known[name] = k  # a start without a build
                k.belief = self.paper(k.expected, k.belief.size)

    def put(self, row):
        self.rows.append(row)
        self.see(row)
        if len(self.rows) >= self.next:
            done = [r for r in self.rows if r.get('seconds')]
            self.again(next_step.Learned().here([k.builds for k in self.known.values()], self.children, [(r['steps'], r['size'], r['seconds']) for r in done], [r['thinking'] for r in done if 'thinking' in r and r['name'] not in ('again', 'on')]))

    def see(self, row, before=None):
        """What one build teaches."""
        steps, loads, parent = row['steps'], row['loads'], self.known.get(row.get('parent'))
        y = next_step.level(loads) if loads else FAILED
        now = y - float(self.learned.lighter(steps, row['size'])) if loads else FAILED
        if row['graph'] not in self.known:
            inner = before.inner if before else self.space.inner(graphs.parse(row['text']))
            if not inner:
                return
            walk = self.walks.get(row.get('walk'))
            belief = self.paper(row['expected'], row['size'], walk)
            self.known[row['graph']] = Known(row['graph'], inner, parent.belief.child().also(belief) if parent else belief, row['expected'])
            if loads and row['expected'] and row['name'] not in ONWARD:
                self.papers.append((row['expected'], now))
                if walk:
                    walk.off.append(now - belief.middle)
            if row['name'] in ONWARD:
                pass
            elif parent:
                self.children.append(now - parent.belief.middle)
        one = self.known[row['graph']]
        if row['name'] in ONWARD:  # says nothing about what the graph gives when it is built anew
            heavier = min(y - row['above'], 5)
            self.onward.saw(row['name'], steps, heavier)
            if parent and parent.level == row['above']:
                parent.own[row['name']].append(heavier)
        elif loads:
            one.belief.saw(y, steps)
            one.builds.append((steps, y, row['size']))
        else:
            one.belief.middle += 3
        if loads and row.get('flyer') and y < one.level:
            one.flyer, one.level, one.own = row['flyer'], y, {kind: [] for kind in ONWARD}
        if not loads:
            return
        self.best = min(self.best, y)
        if not one.loads or y < next_step.level(one.loads):
            one.loads = loads

    def paper(self, expected, size, walk=None):
        """What is known of a graph that was not built, by its estimate: as much heavier as others that were expected to be about the same. Those of one walk are much alike, so how those were counts besides."""
        if expected is None:
            return next_step.Graph(self.learned, 0.0 if self.best == FAILED else self.best, 4.0, size)
        seen = np.array([(expected, 0.0), *((e, now - e) for e, now in self.papers)])  # at first the estimate is taken to be right
        near = np.exp(-(seen[:, 0] - expected) ** 2 / 2)
        near[0], order = 2, np.argsort(seen[:, 1])
        middle = float(seen[order[np.searchsorted(np.cumsum(near[order]), near.sum() / 2)], 1])
        lighter = near * (seen[:, 1] < middle)  # only how far they are off to this side matters
        spread = float(lighter @ (seen[:, 1] - middle) ** 2 + 2 * 1.2 ** 2) / (lighter.sum() + 2) - self.learned.luck ** 2
        own = sum(max(-2, min(2, off)) for off in walk.off) / (len(walk.off) + 2) if walk else 0
        return next_step.Graph(self.learned, expected + middle + own, max(0.2 ** 2, spread), size)

    def ask(self, graph):
        """(expected, loads) by the estimate, or None for what cannot be built: that has no timing."""
        said = graphs.estimate(self.space.exe, graph, self.space.up) if graphs.whole(graph) else None
        return (said['expected'], said['loads']) if said and 'text' in said['timing'] else None

    def choose(self, left):
        """(score, kind, steps, graph or walk) of the best step that can be done in the time that is left, None if nothing is there yet."""
        guess = self.learned.guess(self.rng)
        options = [(self.paper(min(walk.drafts.values(), key=lambda one: one[0])[0], walk.size, walk), 'design', walk) for walk in self.walks.values() if walk.drafts and walk.over()]  # before that its next ones are much lighter
        for k in self.known.values():
            options += [(k.belief.child(guess), 'child', k), (k.belief, 'again', k)]
        if not options:
            return None
        always, pace = self.learned.seconds
        ladder = [next_step.FEWEST]  # three times as many until the time is over
        while always + pace * ladder[-1] * 3 * next_step.USUAL / 1e6 < left:
            ladder.append(ladder[-1] * 3)
        score, steps = next_step.scores([o[0] for o in options], self.best, ladder, left, guess)
        score /= [1 + self.nothing[kind, what.name] for _, kind, what in options]
        best = max(range(len(score)), key=lambda i: (score[i], self.rng.random()))
        found = float(score[best]), options[best][1], int(steps[best]), options[best][2]
        pool = [k for k in self.known.values() if k.flyer]
        steps = next_step.FEWEST
        while pool and always + pace * steps * next_step.USUAL / 1e6 < left:
            for kind in ONWARD:
                score = self.onward.gains(kind, steps, [k.level - self.best for k in pool], [k.own[kind] for k in pool], [k.busy for k in pool])
                score /= always + pace * steps * next_step.USUAL / 1e6
                score /= [1 + self.nothing[kind, k.name] for k in pool]
                best = max(range(len(pool)), key=lambda i: (score[i], self.rng.random()))
                found = max(found, (float(score[best]), kind, steps, pool[best]), key=lambda one: one[0])
            steps *= 3
        return found

    def make(self, kind, what, rng, end):
        """The graph to build for a step with its `expected`, or None if nothing new was found: of all changed copies that can be asked about until `end` the one that should get the lightest flyer."""
        if kind in ('again', 'on'):
            return self.space.graph(what.inner), what.expected
        if kind == 'design':
            with self.lock:
                name = min(what.drafts, key=lambda name: what.drafts[name][0], default=None)
                expected, graph, _ = what.drafts.pop(name) if name else (None, None, None)
            return graph and (graph, expected)
        best, seen = None, set()
        for _ in range(300):  # it gives up where nothing comes
            inner = self.space.child(what.inner, rng, what.loads)
            graph = inner and self.space.graph(inner)
            name = graph and name_of(graph)
            if graph and name not in seen and name not in self.known and (said := self.ask(graph)) and (not best or said[0] < best[1]):
                best = graph, said[0]
            seen.add(name)
            if time.time() > end:
                break
        return best

    def walk(self, number, rng, end):
        """On with the walk of this thread, or with a new one."""
        with self.lock:
            mine = [walk for walk in self.walks.values() if walk.name[0] == number and not walk.over()]
            if not mine:
                mine = [Walk((number, len(self.walks)), max(2, round(self.usual * math.exp(rng.gauss(0, 0.6)))))]  # any size can come
                self.walks[mine[0].name] = mine[0]
        mine[0].go(self, rng, end)

    def work(self, number, end):
        start, walked = time.time(), 0
        while (left := end - time.time()) > 5:
            with self.lock:
                rng, seed = random.Random(self.rng.random()), self.rng.randrange(10 ** 6)
                step = self.choose(left)
            first = not any(walk.over() for walk in self.walks.values() if walk.name[0] == number)
            if not step or walked < WALK * (end - start if first else time.time() - start):
                now = time.time()
                self.walk(number, rng, min(now + 2, end))
                walked += time.time() - now
                continue
            with self.lock:
                score, kind, steps, what = step
                key = kind, what.name
                old, above = (os.path.join(self.out, 'flyers', what.flyer), what.level) if kind in ONWARD else (None, None)
                if old:
                    what.busy += 1
            began = time.time()
            always, pace = self.learned.seconds
            size = what.size if kind == 'design' else len(what.inner[0])
            enough = began + THINK * (always + pace * max(steps, next_step.REFERENCE) * size / 1e6)  # after a short build a long one may follow
            graph, expected = self.make(kind, what, rng, enough) or (None, None)
            with self.lock:
                self.nothing[key] = 0 if graph else self.nothing[key] + 1
                if old and not graph:
                    self.known[key[1]].busy -= 1
            if not graph:
                continue
            thinking, began = time.time() - began, time.time()
            file = f'{number}_{int(began * 100)}'
            path = os.path.join(self.out, 'flyers', file)
            try:
                loads = graphs.build(self.space.exe, graph, steps, seed, path, builders=1, old=old, seconds=max(1, end - began), up=self.space.up)
            except subprocess.TimeoutExpired:
                return
            row = dict(name=kind, moves=self.space.m, cycle=self.space.cycle, size=len(graph[0]), seed=seed, steps=steps, loads=loads, seconds=round(time.time() - began, 2), thinking=round(thinking, 2), score=score, graph=name_of(graph), expected=expected, walk=key[1] if kind == 'design' else None, parent=key[1] if kind in ('child', *ONWARD) else None, above=above, flyer=None, text=graphs.text(graph, self.space.up))
            with self.lock:
                if old:
                    self.known[key[1]].busy -= 1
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
            for r in rows:  # its flyers are beside it, if they are still there
                file = os.path.join(os.path.abspath(os.path.dirname(path)), 'flyers', r.get('flyer') or '')
                r['flyer'] = file if os.path.isfile(file) else None
        else:
            graph, loads = (graphs.parse(open(path).read()), None) if path.endswith('.t') else graphs.look(self.space.exe, path)
            rows = [dict(name='start', steps=3 ** 4 * next_step.REFERENCE, loads=loads, text=graphs.text(graph, self.space.up), flyer=None if path.endswith('.t') else os.path.abspath(path))]
        for row in rows:
            graph = graphs.parse(row['text'])
            if len(graph[0][0]) != self.space.cycle or graph[0][0].count('1') != self.space.m:
                sys.exit(f'{path} has another speed')
            row.update(graph=name_of(graph), size=len(graph[0]), walk=None)  # walks are of one run only
            if 'expected' not in row:
                known = self.known.get(row['graph'])
                row['expected'] = known.expected if known else (graphs.estimate(self.space.exe, graph, self.space.up) or {}).get('expected')
            if path.endswith('.t'):
                self.known[row['graph']] = Known(row['graph'], self.space.inner(graph), self.paper(row['expected'], row['size']), row['expected'])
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
    arg.add_argument('jobs', type=int, help='builds at the same time, one thread each')
    arg.add_argument('start', nargs='*')
    arg.add_argument('--speed', required=True, help='MOVES/CYCLE in ticks, 4/12 is 3.33 bps')
    arg.add_argument('--up', action='store_true', help='flyers that go up: they can have pairs of pistons over a chunk border, and only fly with the borders in the right place')
    arg.add_argument('--usual', type=int, default=next_step.USUAL, help='designs are about this large, but any size can come')
    arg.add_argument('--rhythms', nargs='+', default=(), metavar='WORD', help='only segments that move like these, at any time of the cycle')
    arg.add_argument('--seed', type=int, default=1)
    o = arg.parse_intermixed_args()
    end = time.time() + 60 * o.minutes
    os.makedirs(os.path.join(o.out, 'flyers'), exist_ok=True)
    moves, cycle = map(int, o.speed.split('/'))
    log = os.path.join(o.out, 'log.jsonl')
    search = Search(graphs.Space(os.path.abspath(o.exe), moves, cycle, o.up, o.rhythms), o.out, o.seed + len(graphs.rows_of(log)), o.usual)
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
