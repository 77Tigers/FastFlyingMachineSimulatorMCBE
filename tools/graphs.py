"""Graphs in Python, for any speed: reads, writes, designs and changes them, and has them built by `graph-construct`.

A graph is (words, {(victim, kind, source): moves}). A word has a 1 for every tick at which its segment starts a move; kind is push or pull. `text` is the same as a timing file (.t).
Inside `Space` a graph also says which move everybody makes: ([number of the word], {(victim, tick): (kind, source)})."""
import collections, json, math, os, re, subprocess, threading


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


def text(graph):
    words, arrows = graph
    return ''.join(f'word {w}\n' for w in words) + ''.join(f'arrow {v} {kind} {s} {n}\n' for (v, kind, s), n in sorted(arrows.items()))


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


open_ones = threading.local()  # one program per thread that stays open: what it worked out about the words of one graph helps with the next


def estimate(exe, graph):
    """What `graph-construct estimate` says of a graph with its timing, None if it cannot tell: `loads`, what every segment should weigh; `burden`, to choose by between graphs that are not built yet (lower is better); `strain`, per arrow how much it pulls the flyer apart; and more."""
    if not hasattr(open_ones, 'p') or open_ones.p.poll() is not None:
        open_ones.p = subprocess.Popen([exe, 'estimate', '--many'], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, bufsize=1)
    words, p = graph[0], open_ones.p
    arrows = [line for line in text(graph).splitlines() if line.startswith('arrow')]
    p.stdin.write('\n'.join([f"graph {len(words)} {words[0].count('1')} {len(words[0])}", *arrows, 'steps 100', 'prefer ' + ' '.join(words), 'end']) + '\n')
    p.stdin.flush()
    return json.loads(p.stdout.readline() or 'null')


def loads_of(exe, graph):
    said = estimate(exe, graph)
    return said and said['loads']


def build(exe, graph, steps, seed, path, builders=8, old=None, seconds=None):
    """The loads of the flyer that it writes to PATH.flyer, or None. `steps`: for a flyer of 10 segments, larger ones get more in proportion. `builders`: threads, 1 if many builds go on at the same time. `old`: a flyer to go on from, the graph may be another one. `seconds`: gives up after so long (subprocess.TimeoutExpired)."""
    with open(path + '.t', 'w') as f:
        f.write(text(graph))
    try:
        said = subprocess.run([exe, 'build', '--timing', path + '.t', '--steps', str(steps * len(graph[0]) // 10), '--seed', str(seed), '--builders', str(builders), '-o', path + '.flyer', *(['--from', old] if old else [])], capture_output=True, text=True, timeout=seconds).stdout
    finally:
        os.remove(path + '.t')
    return loads_in(said) if '(0 problems)' in said else None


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
    """What can move whom at one speed, with all words that there are."""

    def __init__(self, exe, moves, cycle):
        said = json.loads(subprocess.run([exe, 'options', str(moves), str(cycle), str(cycle), 'even'], capture_output=True, text=True, check=True).stdout)
        self.exe, self.m, self.cycle = exe, moves, cycle
        self.words = [w.replace('m', '1').replace('.', '0') for w in said['words']]
        self.number = {w: i for i, w in enumerate(self.words)}
        self.by = dict(push=collections.defaultdict(set), pull=collections.defaultdict(set))  # (source, victim): the ticks at which it can
        for o in said['options']:
            self.by[o['kind']][o['x'], o['y']].add(o['t'])
        in_a_row = {''.join('1' if (t - s) % cycle in range(0, 2 * moves, 2) else '0' for t in range(cycle)) for s in range(cycle)}
        self.plain = [i for i, w in enumerate(self.words) if w in in_a_row]  # the words that make all moves in a row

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
                    if t in seen or t not in self.by[kind][words[s], w]:
                        continue
                    seen.add(t)
                    if t not in got or place(got[t], seen):
                        got[t] = i
                        return True
                return False

            if len(slots) != len(ticks) or not all(place(i, set()) for i in range(len(slots))):
                return None
            made.update({(v, t): slots[i] for t, i in got.items()})
        return words, made

    def child(self, inner, rng, loads):
        """A copy with one or a few moves made by somebody else, or an end segment more or less; None if this try gave none. loads: of its lightest flyer, or None. Half of the changes then are about a move that one of the heaviest makes or that moves it, and light segments get work more often."""
        words, made, kind = list(inner[0]), dict(inner[1]), rng.random()
        if kind < .1 and len(words) > 3:
            return self.shorter(words, made, rng)
        if kind < .2:
            parent = rng.randrange(len(words))
            can = [w for w in range(len(self.words)) if set(self.moves(w)) == self.by['push'][words[parent], w]]
            if not can:
                return None
            new = rng.choice(can)
            made.update({(len(words), t): ('push', parent) for t in self.moves(new)})
            words.append(new)
            if rng.random() < .5:
                return words, made
            loads = None
        heavy = [i for i, load in enumerate(loads) if load == max(loads)] if loads else []
        for _ in range(1 + some(rng, .75)):
            h = rng.choice(heavy) if heavy and rng.random() < .5 else None
            v = rng.randrange(len(words)) if h is None else rng.choice(sorted({x for (x, _), (_, s) in made.items() if h in (x, s)}))
            near = sorted(self.near(made, v, 1 + some(rng, 1)) - {v} - ({h} - {v}))
            if not near:
                return None
            s = rng.choices(near, [1.5 ** (min(loads) - loads[x]) for x in near] if loads else None)[0]
            how = rng.choice(('push', 'pull', 'pull'))
            can = [t for t in sorted(self.by[how][words[s], words[v]]) if h in (None, v) or made[v, t][1] == h]
            if not can:
                return None
            for t in can if how == 'push' and rng.random() < .5 else [rng.choice(can)]:
                made[v, t] = (how, s)
        return words, made

    def shorter(self, words, made, rng):
        """Without one segment that moves nobody."""
        movers = {s for _, s in made.values()}
        ends = [v for v in range(len(words)) if v not in movers]
        if not ends:
            return None
        gone = rng.choice(ends)
        new = lambda x: x - (x > gone)
        return [w for i, w in enumerate(words) if i != gone], {(new(x), t): (kind, new(s)) for (x, t), (kind, s) in made.items() if x != gone}

    def near(self, made, v, steps):
        links = collections.defaultdict(set)
        for (x, _), (_, s) in made.items():
            links[x].add(s)
            links[s].add(x)
        found = {v}
        for _ in range(steps):
            found |= {b for a in found for b in links[a]}
        return found

    def design(self, size, rng):
        """A random graph with few partners per segment, as a partner weighs about one block, however many moves the two make for each other: a tree of pushes from one root that is only pulled, and the moves that are left are made by whoever costs least. (inner graph, cost), or None if this try gave none."""
        nodes = self.tree(size, rng, some(rng, size / 10))
        return nodes and self.dress(nodes)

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

    def dress(self, nodes):
        push, pull = self.by['push'], self.by['pull']
        depth, kids, friends, made, todo = [], collections.defaultdict(list), [set() for _ in nodes], {}, []
        for i, (_, p) in enumerate(nodes):
            depth.append(0 if p is None else depth[p] + 1)
            if p is not None:
                kids[p].append(i)
                friends[i].add(p)
                friends[p].add(i)
        for v, (w, p) in enumerate(nodes):
            pushed = push[nodes[p][0], w] if p is not None else set()
            back = {t: s for s in kids[v] for t in self.moves(w) if t in pull[nodes[s][0], w]}  # its children can pull it back
            for t in self.moves(w):
                if t in pushed:
                    made[v, t] = ('push', p)
                elif t in back:
                    made[v, t] = ('pull', back[t])
                else:
                    todo.append((v, t))
            if back and all(t in pushed for t in self.moves(w)):
                t = min(back)
                made[v, t] = ('pull', back[t])
        reach = lambda v, s: .3 * max(0, depth[s] - depth[v] - 2)
        total = 0
        for v, t in todo:
            # A puller stands in front, a pusher behind; the root is never pushed.
            can = [('pull', s, reach(v, s)) for s in range(len(nodes)) if s != v and depth[v] <= depth[s] and t in pull[nodes[s][0], nodes[v][0]]]
            can += [('push', s, reach(s, v)) for s in range(len(nodes)) if s != v and v and depth[s] <= depth[v] and t in push[nodes[s][0], nodes[v][0]]]
            if not can:
                return None
            more = lambda one: 0 if one[1] in friends[v] else min(1, len(friends[one[1]]) - 1) + .5 * max(0, len(friends[one[1]]) - 2) + one[2]
            how, s, far = min(can, key=lambda one: (more(one), depth[one[1]]))
            made[v, t] = (how, s)
            total += far
            friends[v].add(s)
            friends[s].add(v)
        return ([w for w, _ in nodes], made), total + sum(max(0, len(f) - 2) for f in friends) + .5 * sum(max(0, len(f) - 3) for f in friends[1:])
