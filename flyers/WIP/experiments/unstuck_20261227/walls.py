"""6h: what is a fault that is left? In the chains of tilt.py after 920,000 placements: every segment that weighs more than 8 between two that weigh 8, and how the three pushers of those two lie: the same way, turned, or otherwise.   walls.py"""
import collections; from lab import *
def way(sh, i):
    """The lanes of the pistons that push segment i, from the middle one of its glue."""
    m = np.array(sh['middle'])[i]; return tuple(sorted({(round(y - m[0]), round(z - m[1])) for _, _, _, v, _, y, z, x in sh['pistons'] if v == i}))
T = [tuple(sorted(s)) for s in (((0, -1), (0, 1), (1, 0)), ((0, -1), (0, 1), (-1, 0)), ((-1, 0), (1, 0), (0, 1)), ((-1, 0), (1, 0), (0, -1)))]
if __name__ == '__main__':
    kinds, good, count = collections.Counter(), collections.Counter(), []
    for r in rows('tilt'):
        if r['key'][5] != 920000: continue
        l, sh = [x - 20 for x in r['end'][5:]], r['shapes'][2]; n = 0
        for i in range(3, 23):
            if l[i] == 8: good[way(sh, i + 5) in T] += 1
            if l[i] > 8: n += 1
            if l[i] > 8 and l[i - 1] == l[i + 1] == 8:
                a, b = way(sh, i + 4), way(sh, i + 6)
                if a in T and b in T: q = (T.index(a), T.index(b)); kinds['the same way' if a == b else 'the other way round' if {*q} in ({0, 1}, {2, 3}) else 'turned a quarter'] += 1
                else: kinds['otherwise'] += 1
        count.append((r['key'][0], n))
    print('segments at 8 that are the best pattern in one of its 4 directions', dict(good)); print('the two sides of a single fault lie', dict(kinds)); [print(w, 'faults left per chain', sorted(n for k, n in count if k == w)) for w in ('flat', 'front', 'back')]
