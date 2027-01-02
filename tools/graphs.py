"""Graphs in Python, for any speed: reads, writes, designs and changes them, and has them built by `graph-construct`.

A graph is (words, {(victim, kind, source): moves}). A word has a 1 for every tick at which its segment starts a move; kind is push or pull. `text` is the same as a timing file (.t).
Inside `Space` a graph also says which move everybody makes: ([number of the word], {(victim, tick): (kind, source)})."""
import collections, json, math, os, queue, re, subprocess, threading


def parse(said):
    """The graph in a timing file, or in what `graph-construct timing` prints. A dot, a move that one of several segments makes, counts as made by the first of them."""
    lines = [line.split() for line in said.splitlines()]
    words = [p[1] for p in lines if p[:1] == ['word']]
    mover = list(range(len(words))) + [int(p[1]) for p in lines if p[:1] == ['dot']]
    arrows = collections.Counter()
    for p in lines:
        if p[:1] == ['arrow']:
            arrows[int(p[1]), p[2], mover[int(p[3])]] += int(p[4])
    return words, dict(arrows)


def text(graph, up=False):
    """`up`: of a flyer that goes up. Segments that nobody moves are moved from outside (`given`): then the graph is a piece of a flyer."""
    words, arrows = graph
    moved = {v for v, _, _ in arrows}
    return 'up\n' * up + ''.join(f'word {w}\n' for w in words) + ''.join(f'arrow {v} {kind} {s} {n}\n' for (v, kind, s), n in sorted(arrows.items())) + ''.join(f'given {v}\n' for v in range(len(words)) if v not in moved)


def some(rng, usual):
    """A whole number from 0 on, `usual` in the mean, and any number can come."""
    return int(rng.expovariate(math.log(1 + 1 / usual)))


def loads_in(said):
    found = re.search(r'loads \[(.*?)\]', said)
    return [int(x) for x in found[1].split(',')] if found else None


def look(exe, flyer):
    """(graph, loads) of a flyer."""
    said = subprocess.run([exe, 'timing', flyer], capture_output=True, text=True, check=True).stdout
    return parse(said), loads_in(said)


def read(exe, flyer):
    return look(exe, flyer)[0]


def whole(graph):
    """Is it in one piece?"""
    near, seen, walk = collections.defaultdict(set), {0}, [0]
    for v, _, s in graph[1]:
        near[v].add(s)
        near[s].add(v)
    while walk:
        new = near[walk.pop()] - seen
        seen |= new
        walk += new
    return len(seen) == len(graph[0])


open_ones = threading.local()  # one program per thread and EXE that stays open: what it worked out about the words of one graph helps with the next


def estimate(exe, graph, up=False):
    """What `graph-construct estimate` says of a graph with its timing, None if it cannot tell: `loads`, what every segment should weigh; `expected`, the PL that a usual build gets, with a fraction, to choose by between graphs that are not built yet; `strain`, per arrow how much it pulls the flyer apart; and more."""
    known = vars(open_ones)
    if exe not in known or known[exe].poll() is not None:
        known[exe] = subprocess.Popen([exe, 'estimate', '--many'], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, bufsize=1)
    words, p = graph[0], known[exe]
    arrows = [line for line in text(graph).splitlines() if line.startswith('arrow')]
    p.stdin.write('\n'.join([f"graph {len(words)} {words[0].count('1')} {len(words[0])}", *['up'] * up, *arrows, 'words ' + ' '.join(words), 'end']) + '\n')
    p.stdin.flush()
    return json.loads(p.stdout.readline() or 'null')


def loads_of(exe, graph):
    said = estimate(exe, graph)
    return said and said['loads']


def build(exe, graph, steps, seed, path, builders=8, old=None, seconds=None, up=False):
    """The loads of the flyer that it writes to PATH.flyer, or None. `steps`: for a flyer of 10 segments, larger ones get more in proportion. `builders`: threads, 1 if many builds go on at the same time. `old`: a flyer to go on from, the graph may be another one. `seconds`: gives up after so long (subprocess.TimeoutExpired)."""
    with open(path + '.t', 'w') as f:
        f.write(text(graph, up))
    try:
        said = subprocess.run([exe, 'build', '--timing', path + '.t', '--steps', str(steps * len(graph[0]) // 10), '--seed', str(seed), '--builders', str(builders), '-o', path + '.flyer', *(['--from', old] if old else [])], capture_output=True, text=True, timeout=seconds).stdout
    finally:
        os.remove(path + '.t')
    return loads_in(said) if '(0 problems)' in said else None


class Builders:
    """The same for many builds at a time: one program that stays open, so that what their plans have in common is made only once. In a search at 3.08 bps that is most of the work of a short build."""

    def __init__(self, exe, jobs):
        self.exe, self.jobs, self.lock, self.p = exe, jobs, threading.Lock(), None

    def listen(self, p, waiting):
        with p:
            for line in p.stdout:
                out, loads = line.split('\t')
                waiting.pop(out).put(json.loads(loads))
        with self.lock:  # it ended, maybe there was no memory left: the next build starts it anew
            self.p = None
            left = list(waiting.values())
        for one in left:
            one.put([])

    def build(self, graph, steps, seed, path, old=None, seconds=None, up=False):
        """As `build`, with one builder."""
        with open(path + '.t', 'w') as f:
            f.write(text(graph, up))
        done = queue.Queue()
        with self.lock:
            if not self.p:
                self.p, self.waiting = subprocess.Popen([self.exe, 'build', '--many', str(self.jobs)], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, bufsize=1), {}
                threading.Thread(target=self.listen, args=(self.p, self.waiting), daemon=True).start()
            self.waiting[path + '.flyer'] = done
            try:
                self.p.stdin.write('\t'.join((str(steps * len(graph[0]) // 10), str(seed), path + '.t', path + '.flyer', old or '')) + '\n')
            except OSError:
                done.put([])
        try:
            return done.get(timeout=seconds) or None
        except queue.Empty:
            raise subprocess.TimeoutExpired('build', seconds) from None
        finally:
            os.remove(path + '.t')

    def close(self):
        with self.lock:
            if self.p:
                self.p.kill()


def rows_of(log):
    """The lines of a log; one that was cut off, as somebody still writes or was stopped, is left out."""
    rows = []
    for line in open(log) if os.path.exists(log) else ():
        try:
            rows.append(json.loads(line))
        except json.JSONDecodeError:
            pass
    return rows


class Space:
    """What can move whom at one speed, with all words that there are. `up`: for flyers that go up, which can have pairs of pistons over a chunk border. `rhythms`: only these words, at any time of the cycle."""

    def __init__(self, exe, moves, cycle, up=False, rhythms=()):
        # In an odd cycle every segment gets to odd ticks.
        said = json.loads(subprocess.run([exe, 'options', str(moves), str(cycle), str(cycle), 'all' if cycle % 2 or any('1' in w[1::2] for w in rhythms) else 'even', *['--up'] * up, *(['--rhythms', ','.join(rhythms)] if rhythms else [])], capture_output=True, text=True, check=True).stdout)
        self.exe, self.m, self.cycle, self.up = exe, moves, cycle, up
        self.words = [w.replace('m', '1').replace('.', '0') for w in said['words']]
        self.number = {w: i for i, w in enumerate(self.words)}
        self.by = dict(push=collections.defaultdict(set), pull=collections.defaultdict(set))  # (source, victim): the ticks at which it can
        for o in said['options']:
            self.by[o['kind']][o['x'], o['y']].add(o['t'])
        self.bumps = collections.defaultdict(list)  # (source, victim): sets of ticks at which a block of the source pushes it, without a piston; all of a set or none
        for o in said.get('bumps', ()):
            self.bumps[o['x'], o['y']].append(set(o['ticks']))
        self.pairs = collections.defaultdict(list)  # victim: (kind, source, two ticks): the two moves that pistons on two segments with the word of the source make together
        for o in said.get('pairs', ()):
            self.pairs[o['y']].append((o['kind'], o['x'], tuple(o['ticks'])))
        in_a_row = {''.join('1' if (t - s) % cycle in range(0, 2 * moves, 2) else '0' for t in range(cycle)) for s in range(cycle)}
        self.plain = [i for i, w in enumerate(self.words) if w in in_a_row] or list(range(len(self.words)))  # the words that make all moves in a row, if there are any

    def can(self, kind, source, victim):
        """The ticks at which one word can move another, with a piston or without."""
        return self.by[kind][source, victim].union(*self.bumps[source, victim] if kind == 'push' else ())

    def moves(self, word):
        return [t for t, c in enumerate(self.words[word]) if c == '1']

    def graph(self, inner):
        """From the inner form to the usual one."""
        return [self.words[w] for w in inner[0]], dict(collections.Counter((v, kind, s) for (v, _), (kind, s) in inner[1].items()))

    def inner(self, graph):
        """The other way, or None if no way to share out the moves is known."""
        words, made = [self.number.get(w) for w in graph[0]], {}
        if None in words:
            return None
        for v, w in enumerate(words):
            ticks, slots, got = self.moves(w), [(kind, s) for (x, kind, s), n in graph[1].items() if x == v for _ in range(n)], {}

            def place(i, seen):
                kind, s = slots[i]
                for t in ticks:
                    if t in seen or t not in self.can(kind, words[s], w):
                        continue
                    seen.add(t)
                    if t not in got or place(got[t], seen):
                        got[t] = i
                        return True
                return False

            if len(slots) != len(ticks):
                return None
            if not all(place(i, set()) for i in range(len(slots))):
                two = self.in_pairs(words, v, slots)
                if not two:
                    return None
                made.update({(v, t): slot for t, slot in two.items()})
                continue
            made.update({(v, t): slots[i] for t, i in got.items()})
        for copies, ticks in self.copies(words):  # equal copies share out their moves alike
            alike = self.unfold(copies, ticks, self.first(copies, (words, made)))
            if self.graph(alike)[1] == graph[1]:
                return alike
        return words, made

    def in_pairs(self, words, v, slots):
        """The same for one segment whose moves need pairs: who makes each move, or None."""
        todo = [({}, tuple(slots))]
        while todo:
            got, left = todo.pop()
            t = next((t for t in self.moves(words[v]) if t not in got), None)
            if t is None:
                return got
            for kind, s in set(left):
                rest = list(left)
                rest.remove((kind, s))
                if t in self.can(kind, words[s], words[v]):
                    todo.append(({**got, t: (kind, s)}, tuple(rest)))
                for how, x, both in self.pairs[words[v]]:
                    if how == kind and x == words[s] and t in both:
                        other = both[both[0] == t]
                        todo += [({**got, t: (kind, s), other: (kind, z)}, tuple(rest[:i] + rest[i + 1:]))
                                 for i, (k, z) in enumerate(rest) if k == kind and z != s and words[z] == x and other not in got]
        return None

    def later(self, word, ticks):
        w = self.words[word]
        ticks %= self.cycle
        return self.number[w[-ticks:] + w[:-ticks]]

    def copies(self, words):
        """(copies, ticks): the ways in which these words can be those of equal copies, each so many ticks after the one before it; the most copies first."""
        n = len(words)
        for copies in (k for k in range(n, 1, -1) if n % k == 0):
            for ticks in range(0, self.cycle, 2):
                if copies * ticks % self.cycle == 0 and all(self.later(words[i], ticks) == words[(i + n // copies) % n] for i in range(n)):
                    yield copies, ticks

    def fold(self, inner):
        """(copies, ticks, unit) of a graph that consists of equal copies; 1 copy if it does not. In the unit a mover is (how many copies further on, segment)."""
        words, made = inner
        for copies, ticks in [*self.copies(words), (1, 0)]:
            unit = self.first(copies, inner)
            if self.unfold(copies, ticks, unit)[1] == made:
                return copies, ticks, unit

    def first(self, copies, inner):
        words, made = inner
        p = len(words) // copies
        return words[:p], {(v, t): (kind, (s // p, s % p)) for (v, t), (kind, s) in made.items() if v < p}

    def unfold(self, copies, ticks, unit):
        words, made = unit
        p = len(words)
        return ([self.later(w, c * ticks) for c in range(copies) for w in words],
                {(v + c * p, (t + c * ticks) % self.cycle): (kind, (c + b) % copies * p + s) for (v, t), (kind, (b, s)) in made.items() for c in range(copies)})

    def child(self, inner, rng, loads):
        """A copy with one or a few moves made by somebody else, or an end segment more or less; None if this try gave none. loads: of its lightest flyer, or None. Half of the changes then are about a move that one of the heaviest makes or that moves it, and light segments get work more often.
        A graph of equal copies mostly changes in all of them alike."""
        copies, ticks, (words, made) = self.fold(inner)
        if copies > 1 and rng.random() < .1:
            copies, ticks, (words, made) = 1, 0, self.first(1, inner)
        words, made, size, kind = list(words), dict(made), len(words), rng.random()
        done = lambda: self.unfold(copies, ticks, (words, made))
        if kind < .1 and size * copies > 3:
            unit = self.shorter(words, made, rng)
            return unit and self.unfold(copies, ticks, unit)
        if kind < .2:
            parent = rng.randrange(size)
            can = [w for w in range(len(self.words)) if set(self.moves(w)) == self.by['push'][words[parent], w]]
            if not can:
                return None
            new = rng.choice(can)
            made.update({(size, t): ('push', (0, parent)) for t in self.moves(new)})
            words.append(new)
            if rng.random() < .5:
                return done()
            loads = None
        if self.pairs and rng.random() < .3:  # a pair makes two moves of some segment
            return self.paired(words, made, copies, ticks, rng) and done()
        load = loads and [max(loads[v::size]) for v in range(size)]
        heavy = [i for i, l in enumerate(load) if l == max(load)] if load else []
        for _ in range(1 + some(rng, .75)):
            h = rng.choice(heavy) if heavy and rng.random() < .5 else None
            v = rng.randrange(len(words)) if h is None else rng.choice(sorted({x for (x, _), (_, (_, s)) in made.items() if h in (x, s)}))
            near = sorted(x for x in self.near(made, copies, v, 1 + some(rng, 1)) if x != (0, v) and (h in (None, v) or x[1] != h))
            if not near:
                return None
            b, s = rng.choices(near, [1.5 ** (min(load) - load[x]) for _, x in near] if load else None)[0]
            how, mover = rng.choice(('push', 'pull', 'pull')), self.later(words[s], b * ticks)
            can = [t for t in sorted(self.by[how][mover, words[v]]) if h in (None, v) or made[v, t][1][1] == h]
            alone = [bump for bump in self.bumps[mover, words[v]] if h in (None, v) or any(made[v, t][1][1] == h for t in bump)] if how == 'push' else []
            if not can and not alone:
                return None
            if alone and rng.random() < len(alone) / (len(alone) + len(can)):
                can = sorted(rng.choice(alone))
            elif not (how == 'push' and rng.random() < .5):
                can = [rng.choice(can)]
            for t in can:
                made[v, t] = (how, (b, s))
        return done()

    def paired(self, words, made, copies, ticks, rng):
        """Lets two segments that move alike make two moves of a segment as a pair; False if none are near."""
        v = rng.randrange(len(words))
        near = sorted(x for x in self.near(made, copies, v, 2 + some(rng, 1)) if x != (0, v))
        alike = collections.defaultdict(list)
        for b, s in near:
            alike[self.later(words[s], b * ticks)].append((b, s))
        can = [(kind, both, one, two) for kind, x, both in self.pairs[words[v]] for one in alike[x] for two in alike[x] if one != two]
        if not can:
            return False
        kind, both, *who = rng.choice(can)
        made.update({(v, t): (kind, s) for t, s in zip(both, who)})
        return True

    def shorter(self, words, made, rng):
        """A unit without one segment that moves nobody."""
        movers = {s for _, (_, s) in made.values()}
        ends = [v for v in range(len(words)) if v not in movers]
        if not ends:
            return None
        gone = rng.choice(ends)
        new = lambda x: x - (x > gone)
        return [w for i, w in enumerate(words) if i != gone], {(new(x), t): (kind, (b, new(s))) for (x, t), (kind, (b, s)) in made.items() if x != gone}

    def near(self, made, copies, v, steps):
        """Who is at most so many links away from segment v of the first copy."""
        links = collections.defaultdict(set)
        for (x, _), (_, (b, s)) in made.items():
            links[x].add((b, s))
            links[s].add((-b, x))
        found = {(0, v)}
        for _ in range(steps):
            found |= {((a + b) % copies, s) for a, x in found for b, s in links[x]}
        return found

    def design(self, size, rng):
        """A random graph with few partners per segment, as a partner weighs about one block, however many moves the two make for each other: a tree of pushes from one root that is only pulled, and the moves that are left are made by whoever costs least.
        Half of them are several equal copies of such a tree, each some ticks after the one before: one tree often lacks start times that a copy of it has. Copies at the same time lend each other nothing but the other half of a pair. (inner graph, cost), or None if this try gave none."""
        copies = 1 if rng.random() < .5 else 2 + some(rng, 1)
        ticks = [t for t in range(0 if self.pairs else 2, self.cycle, 2) if copies * t % self.cycle == 0]
        copies, ticks = (copies, rng.choice(ticks)) if ticks else (1, 0)
        size = max(1, round(size / copies))
        nodes = self.tree(size, rng, some(rng, size / 10))
        made = nodes and self.dress(nodes, copies, ticks)
        return made and (self.unfold(copies, ticks, made[0]), copies * made[1])

    def tree(self, size, rng, splits):
        """[(word, parent)], in which so many segments push one more than the first."""
        push = self.by['push']
        nodes, kids = [(rng.choice(self.plain) if rng.random() < .8 else rng.randrange(len(self.words)), None)], [0]
        for _ in range(20 * size):
            if len(nodes) == size:
                return nodes
            ends = [i for i, k in enumerate(kids) if k == 0]
            p = rng.choice(ends) if not splits or rng.random() < .75 else rng.randrange(len(nodes))
            if kids[p] and not splits:
                continue
            can = [w for w in range(len(self.words)) if push[nodes[p][0], w]]
            if not can:
                return None
            splits -= kids[p] > 0
            kids[p] += 1
            nodes.append((rng.choices(can, [.05 ** (self.m - len(push[nodes[p][0], w])) for w in can])[0], p))  # mostly all moves, rarely much less
            kids.append(0)
        return None

    def dress(self, nodes, copies=1, ticks=0):
        """The unit of a graph with this tree in every copy, and what it costs."""
        push, pull = self.by['push'], self.by['pull']
        depth, kids, friends, made, todo = [], collections.defaultdict(list), [set() for _ in nodes], {}, []
        for i, (_, p) in enumerate(nodes):
            depth.append(0 if p is None else depth[p] + 1)
            if p is not None:
                kids[p].append(i)
                friends[i].add((0, p))
                friends[p].add((0, i))
        for v, (w, p) in enumerate(nodes):
            pushed = push[nodes[p][0], w] if p is not None else set()
            back = {t: s for s in kids[v] for t in self.moves(w) if t in pull[nodes[s][0], w]}  # its children can pull it back
            for t in self.moves(w):
                if t in pushed:
                    made[v, t] = ('push', (0, p))
                elif t in back:
                    made[v, t] = ('pull', (0, back[t]))
                else:
                    todo.append((v, t))
            if back and all(t in pushed for t in self.moves(w)):
                t = min(back)
                made[v, t] = ('pull', (0, back[t]))
        reach = lambda v, s: .3 * max(0, depth[s] - depth[v] - 2)
        total = 0
        others = [(b, s, self.later(w, b * ticks)) for b in range(copies) for s, (w, _) in enumerate(nodes)]
        for v, t in todo:
            if (v, t) in made:
                continue  # the other half of a pair
            # A puller stands in front, a pusher behind; the root is never pushed.
            can = [('pull', b, s, reach(v, s)) for b, s, w in others if (b, s) != (0, v) and depth[v] <= depth[s] and t in pull[w, nodes[v][0]]]
            can += [('push', b, s, reach(s, v)) for b, s, w in others if (b, s) != (0, v) and v and depth[s] <= depth[v] and t in push[w, nodes[v][0]]]
            two = [(how, one, other, both[both[0] == t]) for how, x, both in self.pairs[nodes[v][0]] if how == 'pull' and t in both and (v, both[both[0] == t]) not in made
                   for one in others for other in others if one != other and one[2] == other[2] == x and min(depth[one[1]], depth[other[1]]) >= depth[v] and (0, v) not in (one[:2], other[:2])]
            if not can and not two:
                return None
            more = lambda one: 0 if one[1:3] in friends[v] else min(1, len(friends[one[2]]) - 1) + .5 * max(0, len(friends[one[2]]) - 2) + one[3]
            cost = lambda pair: sum(more((pair[0], b, s, reach(v, s))) for b, s, _ in pair[1:3]) / 2  # for two moves
            best = min(two, key=cost, default=None)
            if best and (not can or cost(best) < min(map(more, can))):
                how, (b, s, _), (b2, s2, _), t2 = best
                made[v, t2], far = (how, (b2, s2)), reach(v, s) + reach(v, s2)
                friends[v].add((b2, s2))
                friends[s2].add((-b2 % copies, v))
            else:
                how, b, s, far = min(can, key=lambda one: (more(one), depth[one[2]]))
            made[v, t] = (how, (b, s))
            total += far
            friends[v].add((b, s))
            friends[s].add((-b % copies, v))
        return ([w for w, _ in nodes], made), total + sum(max(0, len(f) - 2) for f in friends) + .5 * sum(max(0, len(f) - 3) for f in friends[1:])
