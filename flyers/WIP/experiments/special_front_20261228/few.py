"""Whole flyers at 3.33 bps with a rule for the pushes that the back gives: tools/breed.py with that rule. few.py ALL[/EACH] EXE OUT MINUTES JOBS [START..]
A back segment is one that nobody pushes. It gives at most ALL pushes, and at most EACH to one segment; with EACH it always pushes two or more. So 2 is a back that gives one or two pushes, 3/2 one that gives two to one segment and one to another.
Half of the designs are 2 or more equal copies, which can pull each other's back: a front whose segments all start at one half of the times can only make 2 of the 4 moves of its own back segment, and the other two of a copy half a cycle later."""
import collections, os, sys
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), *4 * ['..']); sys.path.append(os.path.join(ROOT, 'tools'))
import breed, graphs
ALL, *EACH = map(int, sys.argv.pop(1).split('/'))


def given(made):
    """Whom every back segment pushes how often, in a unit or a whole graph."""
    who = lambda s: s[1] if isinstance(s, tuple) else s
    pushed = {v for (v, _), (kind, _) in made.items() if kind == 'push'}
    out = collections.defaultdict(collections.Counter)
    for (v, _), (kind, s) in made.items():
        if kind == 'push' and who(s) not in pushed: out[who(s)][v] += 1
    return out


def fine(made):
    return all(sum(to.values()) <= ALL and (not EACH or len(to) > 1 and max(to.values()) <= EACH[0]) for to in given(made).values())


class Few(graphs.Space):
    def child(self, inner, rng, loads):
        new = super().child(inner, rng, loads)
        return new if new and fine(new[1]) else None

    def tree(self, size, rng, splits):
        nodes = super().tree(size, rng, splits)
        if nodes and EACH and sum(p == 0 for _, p in nodes) == 1:  # the back pushes a second one: the end of a ladder goes there
            can = [w for w in range(len(self.words)) if len(self.by['push'][nodes[0][0], w]) >= 1]
            ends = set(range(2, len(nodes))) - {p for _, p in nodes}
            if not ends: return None
            nodes[rng.choice(sorted(ends))] = rng.choice(can), 0
        return nodes

    def dress(self, nodes, copies=1, ticks=0):
        done = super().dress(nodes, copies, ticks)
        if not done: return None
        (words, made), cost = done
        for root, to in given(made).items():
            left, kept = ALL, collections.Counter()
            order = sorted((m for m, (kind, s) in made.items() if kind == 'push' and s[1] == root), key=lambda m: ((m[1] - self.moves(words[m[0]])[0], m)))
            if EACH: order = sorted(order, key=lambda m: sum(x == m[0] for x, _ in order[:order.index(m)]))  # everybody gets the first one before anybody gets a second
            for v, t in order:
                if left and (not EACH or kept[v] < EACH[0]):
                    left -= 1; kept[v] += 1
                    continue
                friends = {s for (x, _), (_, s) in made.items() if x == v}
                can = [(b, s) for b in range(copies) for s, w in enumerate(words) if (b, s) != (0, v) and s != root and t in self.by['pull'][self.later(w, b * ticks), words[v]]]
                if not can: return None
                made[v, t] = 'pull', min(can, key=lambda s: (s not in friends, s[0], abs(s[1] - v)))
                cost += made[v, t][1] not in friends
        return ((words, made), cost) if fine(made) else None


graphs.Space = Few
if __name__ == '__main__': breed.main()
