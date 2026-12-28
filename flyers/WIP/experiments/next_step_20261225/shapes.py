"""The arrangement of a small flyer as something to count: the shape of each joint (the pistons of one arrow, up to moving, turning and mirroring) and of the whole flyer. shapes.py OUT.jsonl (from small.py)"""
import collections, itertools, json, os, sys
import numpy as np
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from checks import end
import topology as t
TURNS = [(a, s, u) for a in (0, 1) for s in (1, -1) for u in (1, -1)]


def turned(p, k):
    a, s, u = k; y, z, x = p; y, z = (z, y) if a else (y, z); return s * y, u * z, x
def canonical(points):
    """Points with labels (any tuple before the last three numbers), up to moving, turning and mirroring."""
    best = None
    for k in TURNS:
        q = [(p[:-3], turned(p[-3:], k)) for p in points]; low = [min(c[i] for _, c in q) for i in range(3)]
        new = tuple(sorted((l, tuple(c[i] - low[i] for i in range(3))) for l, c in q))
        if best is None or new < best: best = new
    return best
def joints(r):
    of = collections.defaultdict(list)
    for v, s, *c in r['last']['pistons']: of[v, s].append(tuple(c))
    return {k: canonical(v) for k, v in of.items()}
def phase(word):
    """Where a segment is at the start of the clock against an even flight."""
    from checks import mean_shift
    return mean_shift(word)
def whole(r):
    """The flyer as a ring: which segment is called 0 does not count. Along x every segment is taken in its own frame, so the clock does not count either."""
    words = [l.split()[1] for l in r['text'].splitlines() if l.startswith('word')]; n, shift = len(words), [phase(w) for w in words]
    return min(canonical([((s - k) % n, c[0], c[1], round(2 * (c[2] - shift[s]))) for v, s, *c in r['last']['pistons']]) for k in range(n))


if __name__ == '__main__':
    rows = [r for r in t.graphs.rows_of(sys.argv[1]) if r['flies'] and r['last']]; top = np.array([max(r['loads']) for r in rows])
    kinds = {}; name = lambda j: kinds.setdefault(j, len(kinds))
    J = [[name(x) for x in joints(r).values()] for r in rows]; back = {i: k for k, i in kinds.items()}; S = [whole(r) for r in rows]
    best = top.min(); print(len(rows), 'flyers;', len(kinds), 'shapes of joints;', len(set(S)), 'different flyers;', f'{len({s for s, p in zip(S, top) if p == best})} of {sum(top == best)} at PL{best}')
    groups = (('PL%d' % best, top == best), ('next', top == best + 1), ('stuck', top > best + 1)); c = [collections.Counter(j for g, ok in zip(J, w) if ok for j in g) for _, w in groups]
    print('share of the joints, ' + ', '.join(n for n, _ in groups))
    for j, _ in sum(c, collections.Counter()).most_common(14): print('  ', ' '.join(f'{x[j] / max(1, x.total()):6.1%}' for x in c), '  pistons at', [p for _, p in back[j]])
    print('different joints in one flyer:', {n: round(float(np.mean([len(set(g)) for g, ok in zip(J, w) if ok])), 2) for n, w in groups if any(w)})
