"""Which blocks give a piston of a state its power, by the rules of core.py: why_power.py STATE   Prints the pistons that miss it (for some shot) although a segment of the state feeds them in the flyer"""
import sys, json, view as V, core as C, exact_layout as E, lighten as L
def missing(n, tell=False):
    d, W, some, feeds, cells = L.load(n); src = []
    for s, v in cells.items():
        for c, k in v.items():
            if k != 'G': to, kind = C.source(k, c, lambda at: v.get(at) == 'G'); src.append((s, c, to, kind))
    bad = []
    for i, (q, x, who, (y, z)) in enumerate(some):
        ways = {}
        for r in q.roles:
            for shot in r.shots: ways[shot[0]] = [(s, c) for s, c, to, kind in src if abs(to[0] - y) + abs(to[1] - z) <= 1 and W.fires(kind, s, q, r, (to[0], to[1]) != (y, z), to[2] - x, shot)]
        if not all(ways.values()): bad.append((i, q.victim, 'pull' if q.sticky else 'push', (y, z), x, ways, sorted(feeds[i]), feeds[i] <= set(d['core'])))
        if tell and i in tell: print(i, ways)
    return bad
if __name__ == '__main__':
    for b in missing(sys.argv[1], (0, 1, 2)): print(b)
