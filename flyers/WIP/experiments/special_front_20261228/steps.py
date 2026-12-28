"""The user's way to an engine in steps: a front that needs 2 moves from outside, then 1, then 0. steps.py EXE OUT MINUTES JOBS HELP SIZES: HELP is like push2, push1, pull1 or none; the first segment gets those moves from outside and all others from the front, and SIZES like 6-14 is how many segments there are.
As fronts.py, but here segment 0 belongs to the front, and may push as much as it wants."""
import os, sys, threading, time
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import fronts  # finds the tools
import breed, graphs, next_step


class Steps(fronts.Fronts):
    behind = False

    def __init__(self, exe, how, sizes):
        super().__init__(exe, range(100), sizes)
        self.how, fronts.OUTSIDE = how[:4], 0 if how == 'none' else int(how[4:])

    def fine(self, words, made):
        n = len(words) - fronts.OUTSIDE
        used = {s for _, s in made.values()}
        return sum(v == 0 for v, _ in made) == 4 and all(v in used for v in range(n)) and graphs.whole(self.graph((words, made)))

    def design(self, size, rng):
        words, made = self.plan(rng) or (None, None)
        return ((words, made), self.cost(words, made)) if made and self.fine(words, made) else None

    def plan(self, rng):
        """A tree of pushes of tools/graphs.py; then somebody outside makes moves of its root."""
        size = rng.choice(self.sizes)
        nodes = self.tree(size, rng, graphs.some(rng, size / 8))
        if not nodes or nodes[0][0] not in self.plain: return None
        turn = next(t for t in range(0, 12, 2) if self.later(nodes[0][0], t) == self.root)
        words = [self.later(w, turn) for w, _ in nodes]
        made = {(v, t): ('push', p) for v, (_, p) in enumerate(nodes) if v for t in self.moves(words[v]) if t in self.by['push'][words[p], words[v]]}
        for v in range(1, size):  # mostly one of the moves is a pull by a segment that it pushes
            own = [m for m in made if m[0] == v]
            if len(own) == 4 and any(p == v for _, p in nodes): del made[rng.choice(own)]
        words, made = self.outside(words, made, rng)
        return words, self.fill(words, made, rng)

    def outside(self, words, made, rng):
        ticks = rng.sample(self.moves(self.root), fronts.OUTSIDE)
        for t in ticks:
            made[0, t] = self.how, len(words)
            words = [*words, next(x for x in self.plain if t in self.by[self.how][x, self.root])]
        return words, made

    def fill(self, words, made, rng):
        done = super().fill(words, made, rng)
        if done is None: return None
        for t in self.moves(words[0]):
            if (0, t) in done: continue
            can = [w for w in self.ways(words, 0)[t] if w[0] == 'pull']
            if not can: return None
            friends = {s for (v, _), (_, s) in done.items() if v == 0} | {v for (v, _), (_, s) in done.items() if s == 0}
            done[0, t] = rng.choices(can, [4 if s in friends else 1 for _, s in can])[0]
        return done

    def child(self, inner, rng, loads):
        words, made = inner
        n = len(words) - fronts.OUTSIDE
        if rng.random() < .2:
            made = {m: how for m, how in made.items() if m[0] or how[1] >= n}
            made = self.fill(words, made, rng)
            return (words, made) if made and self.fine(words, made) else None
        return self.change(inner, rng)

    def change(self, inner, rng):
        words, made = list(inner[0]), dict(inner[1]); n, kind = len(words) - fronts.OUTSIDE, rng.random()
        if kind < .2:
            v = rng.randrange(n); near = [x for x in range(len(self.words)) if self.by['push'][words[v], x]]
            words.insert(n, rng.choice([x for x in near if x in self.plain] or near)); up = lambda s: s + (s >= n)
            made = {(v, t): (k, up(s)) for (v, t), (k, s) in made.items()}
            made.update({(n, t): ('push', v) for t in self.by['push'][words[v], words[n]] if t in self.moves(words[n])})
            free = [m for m in made if m[0] != n and made[m][1] < n and m[1] in self.by['pull'][words[n], words[m[0]]]]
            if not free: return None
            made[rng.choice(free)] = 'pull', n
        elif kind < .35 and n > 3:
            gone = rng.randrange(1, n); del words[gone]; down = lambda s: s - (s > gone)
            made = {(down(v), t): (k, down(s)) for (v, t), (k, s) in made.items() if gone not in (v, s)}
        else:
            for _ in range(1 + graphs.some(rng, 1)): made.pop(rng.choice([m for m in made if made[m][1] < n]), None)
        made = self.fill(words, made, rng)
        return (words, made) if made and self.fine(words, made) else None


if __name__ == '__main__':
    exe, out, minutes, jobs, how = os.path.abspath(sys.argv[1]), sys.argv[2], float(sys.argv[3]), int(sys.argv[4]), sys.argv[5]
    low, high = map(int, sys.argv[6].split('-'))
    graphs.build, next_step.USUAL, next_step.REFERENCE, breed.ONWARD = fronts.build, 9, 3000, ()
    os.makedirs(os.path.join(out, 'flyers'), exist_ok=True); log = os.path.join(out, 'log.jsonl')
    search = fronts.Search(Steps(exe, how, range(low, high + 1)), out, len(graphs.rows_of(log)) + 1)
    if os.path.exists(log): search.start(log)
    end = time.time() + 60 * minutes
    threads = [threading.Thread(target=search.work, args=(n, end)) for n in range(jobs)]
    for t in threads: t.start()
    for t in threads: t.join()
    search.show()
