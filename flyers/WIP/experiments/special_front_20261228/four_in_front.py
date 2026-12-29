"""Two backs with the rhythm mmwmmw that push two segments each, and those four segments make all the pulls on the backs: tools/breed.py for only such flyers. four_in_front.py EXE OUT MINUTES JOBS [START..] --speed 4/12
From section 10 of the notes: the only layout at 3.33 bps in which all pulls on the back come from right in front."""
import itertools, os, sys
sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), *4 * ['..'], 'tools'))
import breed, graphs
HALF = 6  # ticks between the two copies


class Four(graphs.Space):
    def fits(self, inner):
        words, made = inner
        pusher = {}
        for (v, _), (kind, s) in made.items():
            if kind == 'push': pusher.setdefault(v, set()).add(s)
        backs = {v for v in range(len(words)) if v not in pusher}
        front = {b: {v for v, by in pusher.items() if b in by} for b in backs}
        name = lambda v: self.words[words[v]]
        return len(backs) >= 2 and all(name(b)[HALF:] == name(b)[:HALF] and len(front[b]) >= 2 for b in backs) and all(kind != 'pull' or v not in backs or any(s in f for f in front.values()) for (v, _), (kind, s) in made.items())

    def child(self, inner, rng, loads):
        new = super().child(inner, rng, loads)
        return new if new and self.fits(new) else None

    def cores(self):
        """(back, a, b, who of (copy, segment) makes the pull at each tick)"""
        if not hasattr(self, 'found'):
            W, push, pull, self.found = range(len(self.words)), self.by['push'], self.by['pull'], []
            for w in W:
                if self.words[w][HALF:] != self.words[w][:HALF]: continue
                for a, b in itertools.product(W, W):
                    if a >= b or not push[w, a] or not push[w, b]: continue
                    for four in itertools.permutations([(0, 1), (0, 2), (1, 1), (1, 2)]):
                        if all(t in pull[self.later((a, b)[s - 1], c * HALF), w] for t, (c, s) in zip(self.moves(w), four)): self.found.append((w, a, b, four))
        return self.found

    def design(self, size, rng):
        push, pull = self.by['push'], self.by['pull']; back, a, b, four = rng.choice(self.cores())
        words, parent, kids = [back, a, b], [None, 0, 0], [2, 0, 0]
        while len(words) < max(3, round(size / 2)):
            p = rng.choice([i for i, k in enumerate(kids) if not k] if rng.random() < .85 else range(1, len(words)))
            can = [w for w in range(len(self.words)) if push[words[p], w]]
            words.append(rng.choices(can, [.1 ** (self.m - len(push[words[p], w])) for w in can])[0]); parent.append(p); kids[p] += 1; kids.append(0)
        made = {(0, t): ('pull', who) for t, who in zip(self.moves(back), four)}; cost = 0
        for v in range(1, len(words)):
            ticks, can = self.moves(words[v]), [t for t in push[words[parent[v]], words[v]]]
            behind = rng.sample(can, 1) if parent[v] == 0 else can
            child = [c for c in range(len(words)) if parent[c] == v]
            if parent[v] and child:  # one of its moves by who it pushes
                own = [t for t in ticks if any(t in pull[words[c], words[v]] for c in child)]
                if own and len(behind) == self.m: behind = [t for t in behind if t != rng.choice(own)] if len(own) == 1 else [t for t in behind if t != own[rng.randrange(len(own))]]
            friends = {(0, c) for c in child} | {who[1] for (x, _), who in made.items() if x == v}
            for t in ticks:
                if t in behind: made[v, t] = 'push', (0, parent[v]); continue
                some = [(c, s) for c in (0, 1) for s in range(1, len(words)) if (c, s) != (0, v) and (c, s) != (0, parent[v]) and t in pull[self.later(words[s], c * HALF), words[v]]]
                if not some: return None
                who = min(some, key=lambda x: (x not in friends, abs(x[1] - v) + rng.random() * 3)); cost += who not in friends; friends.add(who); made[v, t] = 'pull', who
        done = self.unfold(2, HALF, (words, made))
        return (done, 2 * cost) if self.fits(done) else None


graphs.Space = Four
if __name__ == '__main__':
    if sys.argv[1] == 'test':
        import random
        s, rng = Four(os.path.abspath(sys.argv[2]), 4, 12), random.Random(1); print(len(s.cores()), 'cores')
        got = [d for d in (s.design(n, rng) for n in (6, 10, 14, 20) for _ in range(200)) if d]; good = [d for d in got if s.inner(s.graph(d[0])) and graphs.whole(s.graph(d[0]))]
        print(len(got), 'designs,', len(good), 'valid'); print(graphs.text(s.graph(min(good, key=lambda d: d[1])[0])))
    else: breed.main()
