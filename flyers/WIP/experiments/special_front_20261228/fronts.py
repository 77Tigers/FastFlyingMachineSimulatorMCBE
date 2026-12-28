"""Searches for a front that takes few pushes from the back and pulls it once. fronts.py EXE OUT MINUTES JOBS PUSHES [SIZES [MOST [PULLS]]]: PUSHES like 1,2 (how many the root may give, in all), SIZES like 3-9 (segments of the front), MOST: so many of them at most to one segment, PULLS: how many moves of the root the front makes (1).

Segment 0 is the root of the back: PULLS of its moves are pulls by the front, the others are pulls by segments that something outside moves (the last ones), so what those weigh does not count. Everybody else is moved by the front or by the root.
The search itself is that of tools/breed.py with its score; only the designs and the changes are made here."""
import collections, itertools, os, sys, threading, time
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), *4 * ['..']); sys.path.append(os.path.join(ROOT, 'tools'))
import breed, graphs, next_step
OUTSIDE = 3


class Fronts(graphs.Space):
    behind = True  # segment 0 is behind all others, so it pulls nobody

    def __init__(self, exe, pushes, sizes, most=4):
        super().__init__(exe, 4, 12)
        self.pushes, self.sizes, self.most = pushes, sizes, most
        self.root = next(w for w in self.plain if self.words[w].startswith('1010101'))

    def inner(self, graph):
        words = [self.number[w] for w in graph[0]]
        moved = {v for v, _, _ in graph[1]}
        made = {}
        for v in moved:
            slots = [(kind, s) for (x, kind, s), n in sorted(graph[1].items()) if x == v for _ in range(n)]
            for order in itertools.permutations(self.moves(words[v])):
                if all(t in self.by[kind][words[s], words[v]] for (kind, s), t in zip(slots, order)):
                    made.update({(v, t): slot for slot, t in zip(slots, order)}); break
            else: return None
        return words, made

    def ways(self, words, v):
        """Per move of v who can make it: [(kind, segment)]."""
        n = len(words) - OUTSIDE
        return {t: [(kind, s) for kind in ('push', 'pull') for s in range(n) if s != v and (s or kind == 'push' or not self.behind) and t in self.by[kind][words[s], words[v]]] for t in self.moves(words[v])}

    def cost(self, words, made):
        """Partners beyond two per segment, and everybody who should be in front of somebody that is in front of it."""
        n = len(words) - OUTSIDE
        friends, ahead = [set() for _ in words], collections.defaultdict(set)
        for (v, _), (kind, s) in made.items():
            friends[v].add(s); friends[s].add(v)
            behind, front = (s, v) if kind == 'push' else (v, s)
            ahead[behind].add(front)
        def loops(a, seen):
            for b in ahead[a]:
                if b in seen: return 1
                if loops(b, seen | {b}): return 1
            return 0
        return sum(max(0, len(f) - 2) for f in friends[1:n]) + max(0, len(friends[0]) - 4) + 2 * loops(0, {0})

    def fine(self, words, made):
        n = len(words) - OUTSIDE
        given = sum(s == 0 for _, s in made.values())
        used = {s for _, s in made.values()}
        # Whoever helps nobody is no use, but as an end it may be.
        return given in self.pushes and sum(v == 0 and s < n for (v, _), (_, s) in made.items()) == 4 - OUTSIDE and all(v in used for v in range(1, n)) and graphs.whole(self.graph((words, made)))

    def fill(self, words, made, rng):
        """Lets somebody make every move that nobody makes: mostly those that are partners already."""
        n = len(words) - OUTSIDE
        friends = collections.defaultdict(set)
        for (v, _), (_, s) in made.items(): friends[v].add(s); friends[s].add(v)
        left = max(self.pushes) - sum(s == 0 for _, s in made.values())
        todo = [(v, t) for v in range(1, n) for t in self.moves(words[v]) if (v, t) not in made]; rng.shuffle(todo)
        for v, t in todo:
            full = sum(x == v and s == 0 for (x, _), (_, s) in made.items()) >= self.most
            can = [(kind, s) for kind, s in self.ways(words, v)[t] if s or left > 0 and not full]
            if not can: return None
            kind, s = rng.choices(can, [(8 if s in friends[v] else 1) / (1 + len(friends[s])) for _, s in can])[0]
            left -= s == 0
            made[v, t] = kind, s; friends[v].add(s); friends[s].add(v)
        return made

    def pulled(self, words, ticks, made, n, rng):
        """Somebody of the front pulls the root at these times."""
        for t in ticks:
            pullers = [s for s in range(1, n) if t in self.by['pull'][words[s], words[0]]]
            if not pullers: return None
            friends = {s for (v, _), (_, s) in made.items() if v == 0} | {v for (v, _), (_, s) in made.items() if s == 0}
            made[0, t] = 'pull', rng.choices(pullers, [3 if s in friends else 1 for s in pullers])[0]
        return made

    def design(self, size, rng):
        size = rng.choice(self.sizes)
        w = [self.root]
        for i in range(size):  # mostly somebody that an earlier one can push
            near = [x for x in range(len(self.words)) if self.by['push'][w[rng.randrange(max(0, len(w) - 2), len(w))], x]]
            if not near: return None
            w.append(rng.choice([x for x in near if x in self.plain] or near) if rng.random() < .75 else rng.randrange(len(self.words)))
        ticks = self.moves(self.root)
        own = rng.sample(ticks, 4 - OUTSIDE)
        made, words = self.pulled(w, own, {}, size + 1, rng), list(w)
        if made is None: return None
        for u in ticks:
            if u not in own:
                made[0, u] = 'pull', len(words); words.append(next(x for x in self.plain if u in self.by['pull'][x, self.root]))
        made = self.fill(words, made, rng)
        return ((words, made), self.cost(words, made)) if made and self.fine(words, made) else None

    def child(self, inner, rng, loads):
        words, made = list(inner[0]), dict(inner[1])
        n, kind = len(words) - OUTSIDE, rng.random()
        if kind < .2:  # another segment, that somebody of the front uses
            words.insert(n, rng.randrange(len(self.words)))
            up = lambda s: s + (s >= n)
            made = {(v, t): (k, up(s)) for (v, t), (k, s) in made.items()}
            v = rng.randrange(1, n); t = rng.choice(self.moves(words[v]))
            how = [k for k in ('push', 'pull') if t in self.by[k][words[n], words[v]]]
            if not how: return None
            made[v, t] = rng.choice(how), n
        elif kind < .35 and n > 2:
            gone = rng.randrange(1, n)
            del words[gone]
            down = lambda s: s - (s > gone)
            made = {(down(v), t): (k, down(s)) for (v, t), (k, s) in made.items() if gone not in (v, s)}
        elif kind < .5:  # another word
            v = rng.randrange(1, n); words[v] = rng.randrange(len(self.words))
            made = {(x, t): (k, s) for (x, t), (k, s) in made.items() if x != v and (s != v or t in self.by[k][words[s], words[x]])}
        elif kind < .6:  # somebody else pulls the root
            own = [t for t in self.moves(words[0]) if made[0, t][1] < n]; del made[0, rng.choice(own)]
        else:
            for _ in range(1 + graphs.some(rng, 1)): made.pop(rng.choice([m for m in made if m[0]]), None)
        made = self.pulled(words, [t for t in self.moves(words[0]) if (0, t) not in made], made, len(words) - OUTSIDE, rng)
        made = made and self.fill(words, made, rng)
        return (words, made) if made and self.fine(words, made) else None


class Search(breed.Search):
    def make(self, kind, what, steps, rng):
        if kind in ('again', 'on'): return self.space.graph(what.inner)
        found = []
        for _ in range(60):
            if kind == 'design':
                one = self.space.design(what, rng)
            else:
                one = self.space.child(what.inner, rng, what.loads); one = one and (one, self.space.cost(*one))
            if one and breed.name_of(self.space.graph(one[0])) not in self.known: found.append(one)
        return self.space.graph(min(found, key=lambda one: one[1])[0]) if found else None


def build(exe, graph, steps, seed, path, builders=1, old=None, seconds=None):
    """As graphs.build, but of a piece: what is moved from outside counts as 0."""
    import subprocess
    with open(path + '.t', 'w') as f: f.write(graphs.text(graph))
    said = subprocess.run([exe, 'build', '--timing', path + '.t', '--steps', str(max(1, steps * len(graph[0]) // 10)), '--seed', str(seed), '--builders', '1', '-o', path + '.txt', *(['--from', old] if old else [])], capture_output=True, text=True, timeout=seconds).stdout
    os.remove(path + '.t')
    loads = graphs.loads_in(said)
    if loads: os.replace(path + '.txt', path + '.flyer.txt')
    moved = {v for v, _, _ in graph[1]}
    return loads and [l if v in moved else 0 for v, l in enumerate(loads)]


if __name__ == '__main__':
    exe, out, minutes, jobs, pushes = os.path.abspath(sys.argv[1]), sys.argv[2], float(sys.argv[3]), int(sys.argv[4]), {int(p) for p in sys.argv[5].split(',')}
    low, high = map(int, (sys.argv[6] if len(sys.argv) > 6 else '3-9').split('-'))
    if len(sys.argv) > 8: OUTSIDE = 4 - int(sys.argv[8])
    graphs.build, next_step.USUAL, next_step.REFERENCE = build, 9, 1500  # these are small: more of them say more than longer ones
    breed.ONWARD = ()  # every build from nothing: they are small
    os.makedirs(os.path.join(out, 'flyers'), exist_ok=True)
    search = Search(Fronts(exe, pushes, range(low, high + 1), int(sys.argv[7]) if len(sys.argv) > 7 else 4), out, len(graphs.rows_of(os.path.join(out, 'log.jsonl'))) + 1)
    if os.path.exists(os.path.join(out, 'log.jsonl')): search.start(os.path.join(out, 'log.jsonl'))
    end = time.time() + 60 * minutes
    threads = [threading.Thread(target=search.work, args=(n, end)) for n in range(jobs)]
    for t in threads: t.start()
    for t in threads: t.join()
    search.show()
