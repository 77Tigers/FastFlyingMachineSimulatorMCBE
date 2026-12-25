"""Loops of any words, by least reach per segment: cycles.py MAXLENGTH [BUILD STEPS]   Uses out/words.json (words.py). Every segment is pushed at least 3 times by the next one; its fourth move is a push too or a pull by any of the loop, or else by nobody here
(marked ?). Sum of the steps = what the loop has to reach back."""
import json, sys, itertools, collections, rings, words as Q
P = Q.P; C = 12; turn = P.turned; data = json.load(open('out/words.json')); by = collections.defaultdict(dict)
for v, w, g in data:
    for k in range(C): by[turn(v, k)][turn(w, k)] = g
name = lambda w: P.NAMES.get(w) or next(f'{w}'.strip() for _ in [0])
def step(g):
    """The least reach when slots with a push all count: the largest step any three of its pushes need, taking the shortest way of each."""
    s = sorted(min(g[f'push{i}']) for i in range(1, 5) if f'push{i}' in g); return s[2] if len(s) > 2 else None
edges = {v: {w: step(g) for w, g in to.items() if step(g) is not None} for v, to in by.items()}
def cycles(n):
    out = {}
    for first in {Q.least(w) for w in edges}:
        def go(path, total):
            if len(path) == n:
                s = edges.get(path[-1], {}).get(first)
                if s is not None:
                    key = min(tuple(turn(x, k) for x in path[i:] + path[:i]) for i in range(n) for k in range(C)); out.setdefault(key, total + s)
                return
            for w, s in edges.get(path[-1], {}).items(): go(path + [w], total + s)
        go([first], 0)
    return out
if __name__ == '__main__':
    rows = []
    for n in range(2, int(sys.argv[1]) + 1): rows += [(t / n, t, c) for c, t in cycles(n).items()]
    rows.sort(key=lambda r: (round(r[0], 3), len(r[2]))); print(len(rows), 'loops')
    for r, t, c in rows[:int(sys.argv[2]) if sys.argv[2:] else 30]: print(f'{r:.2f} per segment, {t:.1f} in all, {len(c)}:', ' <- '.join(name(w) for w in c))
