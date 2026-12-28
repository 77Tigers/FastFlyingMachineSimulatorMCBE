"""Flyers of several copies of one unit, each some ticks later than the one beside it, that give each other the start times that they lack: breed.py with other graphs. copies.py EXE OUT MINUTES JOBS --speed MOVES/CYCLE [--copies 2,3,4,6] [--loops] [--onward] [--plain: any graph] [START..]  (START before the options)
Everything that changes changes in all copies. A unit is a tree of pushes (its root is only pulled); --loops: the root of each unit may also be pushed by a copy beside it."""
import collections, os, random, sys
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), *4 * ['..']); sys.path.append(os.path.join(ROOT, 'tools')); import breed, graphs, next_step
class Copies(graphs.Space):
    many, loops = (2, 3, 4, 6), False
    def later(self, w, d): x = self.words[w]; d %= self.cycle; return self.number[x[-d:] + x[:-d] if d else x]
    def inner(self, graph):
        """Which piston makes which move, alike in all copies if the graph has copies."""
        got = super().inner(graph)
        if not got: return got
        words, made = got; n = len(words)
        for k in (k for k in range(n, 1, -1) if n % k == 0):
            p = n // k
            for d in range(0, self.cycle, 2):
                if k * d % self.cycle or any(self.later(words[i], d) != words[(i + p) % n] for i in range(n)): continue
                unit = tuple(words[:p]), {(v, t): (how, s // p, s % p) for (v, t), (how, s) in made.items() if v < p}; new = self.unfold(k, d, unit)
                if self.graph(new)[1] == graph[1]: return new
        return got
    def fold(self, inner):
        """(copies, ticks between two, unit): the unit has its own words, and per move (kind, how many copies further, segment)."""
        words, made = inner; n = len(words)
        for k in range(n, 0, -1):
            if n % k: continue
            p = n // k
            for d in range(0, self.cycle, 2):
                if k > 1 and (k * d) % self.cycle: continue
                if all(self.later(words[i], d) == words[(i + p) % n] for i in range(n)) and all(made.get(((v + p) % n, (t + d) % self.cycle)) == (kind, (s + p) % n) for (v, t), (kind, s) in made.items()): return k, d, (words[:p], {(v, t): (kind, s // p, s % p) for (v, t), (kind, s) in made.items() if v < p})
    def unfold(self, k, d, unit):
        words, made = unit; p = len(words)
        return [self.later(w, c * d) for c in range(k) for w in words], {(v + c * p, (t + c * d) % self.cycle): (kind, (c + b) % k * p + s) for (v, t), (kind, b, s) in made.items() for c in range(k)}
    def child(self, inner, rng, loads):
        k, d, (words, made) = self.fold(inner); p = len(words); words, made = list(words), dict(made); kind = rng.random(); full = lambda b, s: self.later(words[s], b * d)
        if kind < .1 and p > 2:
            ends = [v for v in range(p) if all(s != v for _, _, s in made.values())]
            if not ends: return None
            g = rng.choice(ends); new = lambda x: x - (x > g); return self.unfold(k, d, ([w for i, w in enumerate(words) if i != g], {(new(v), t): (how, b, new(s)) for (v, t), (how, b, s) in made.items() if v != g}))
        if kind < .25:
            q = rng.randrange(p); can = [w for w in range(len(self.words)) if set(self.moves(w)) == self.by['push'][words[q], w]]
            if not can: return None
            w = rng.choice(can); made.update({(p, t): ('push', 0, q) for t in self.moves(w)}); words.append(w); p += 1
            if rng.random() < .5: return self.unfold(k, d, (words, made))
            loads = None
        load = [max(loads[i::p]) for i in range(p)] if loads else [0] * p; heavy = [i for i in range(p) if load[i] == max(load)] if loads else []
        for _ in range(1 + graphs.some(rng, .75)):
            h = rng.choice(heavy) if heavy and rng.random() < .5 else None; mine = sorted(x for x in made if h is None or h in (x[0], made[x][2]))
            v, t = rng.choice(mine); can = [(how, b, s) for how in ('push', 'pull') for b in range(k) for s in range(p) if (b, s) != (0, v) and t in self.by[how][full(b, s), words[v]] and (h is None or h == v or s != h)]
            if rng.random() < .8:  # mostly somebody who is a partner already, or the partner of one
                one = lambda u: {(b, s) for (x, _), (_, b, s) in made.items() if x == u} | {(-b % k, x) for (x, _), (_, b, s) in made.items() if s == u}
                near = one(v) | {((b + c) % k, s) for b, u in one(v) for c, s in one(u)}; can = [c for c in can if c[1:] in near]
            if not can: return None
            made[v, t] = how, b, s = rng.choices(can, [1.5 ** (min(load) - load[c[2]]) * (1 if c[0] == 'pull' else .5) for c in can])[0]
            if how == 'push' and rng.random() < .5: made.update({(v, u): made[v, t] for u in self.by['push'][full(b, s), words[v]]})
        return self.unfold(k, d, (words, made))
    def design(self, size, rng):
        k = rng.choice(self.many); d = rng.choice([d for d in range(0, self.cycle, 2) if k * d % self.cycle == 0 and (d or k == 2)] or [0]); p = max(1, round(size / k)); nodes = self.tree(p, rng, graphs.some(rng, p / 10))
        if not nodes: return None
        words = [w for w, _ in nodes]; made = {}; friends = [set() for _ in nodes]; depth = []; full = lambda b, s: self.later(words[s], b * d)
        for i, (_, q) in enumerate(nodes): depth.append(0 if q is None else depth[q] + 1)
        def link(v, t, how, b, s): made[v, t] = how, b, s; friends[v].add((b, s)); friends[s].add((-b % k, v))
        todo = []; cost = 0
        for v, (w, q) in enumerate(nodes):
            for t in self.moves(w):
                if q is not None and t in self.by['push'][words[q], w]: link(v, t, 'push', 0, q)
                else: todo.append((v, t))
        for v, (w, q) in enumerate(nodes):  # one child pulls back
            back = [(t, s) for s in range(v + 1, p) if nodes[s][1] == v for t in self.by['pull'][words[s], w]]
            if back and all((v, t) in made for t in self.moves(w)): t, s = min(back); link(v, t, 'pull', 0, s)
        for v, t in todo:
            can = [(how, b, s) for how in (('pull', 'push') if self.loops else ('pull',)) for b in range(k) for s in range(p) if (b, s) != (0, v) and depth[s] >= depth[v] and t in self.by[how][full(b, s), words[v]]]
            if not can: return None
            more = lambda c: 0 if c[1:] in friends[v] else min(1, len(friends[c[2]]) - 1) + .5 * max(0, len(friends[c[2]]) - 2) + .3 * max(0, depth[c[2]] - depth[v] - 2) + rng.random() * .8
            c = min(can, key=more); cost += more(c); link(v, t, *c)
        return self.unfold(k, d, (words, made)), cost / p + sum(max(0, len(f) - 2) for f in friends) / p
class Onward(breed.Search):
    """Only goes on from the blocks of flyers that are there (`change` and `on`), by the same score."""
    def choose(self, left):
        always, pace = self.learned.seconds; found = -1, None, None, None; pool = [k for k in self.known.values() if k.flyer and k.inner and (not hasattr(self.space, 'fold') or self.space.fold(k.inner)[0] > 1)]; steps = next_step.REFERENCE // 9
        while always + pace * steps * next_step.USUAL / 1e6 < left:
            for kind in breed.ONWARD:
                score = self.onward.gains(kind, steps, [k.level - self.best for k in pool], [k.own[kind] for k in pool], [k.busy for k in pool]) / (always + pace * steps * next_step.USUAL / 1e6) / [1 + self.nothing[kind, k.name] for k in pool]
                best = max(range(len(pool)), key=lambda i: (score[i], self.rng.random())); found = max(found, (float(score[best]), kind, steps, pool[best]), key=lambda one: one[0])
            steps *= 3
        return found
if __name__ == '__main__':
    argv = sys.argv[1:]
    if '--copies' in argv: i = argv.index('--copies'); Copies.many = tuple(map(int, argv[i + 1].split(','))); del argv[i:i + 2]
    if '--loops' in argv: Copies.loops = True; argv.remove('--loops')
    if '--onward' in argv: argv.remove('--onward'); breed.Search = Onward
    plain = '--plain' in argv; plain and argv.remove('--plain'); sys.argv = [sys.argv[0], *argv]
    if not plain: graphs.Space = Copies
    breed.main()
