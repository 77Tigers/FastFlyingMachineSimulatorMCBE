"""Fast carrier-coverage test of a gen6w skeleton: a carrier of need (piston, t) is a G cell of a body moving at t
on a neighbour of the piston (or behind it), so only those cells are tried (A bodies' needs; B is the image).
usage: python cover6.py GEOM...   or   python cover6.py tight IDX:REV ...    -> uncovered needs per geometry"""
import sys, time
sys.path.insert(0, '../ptp')
import gen6w
from spacetime_route import _key
NB = [(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)]
def cover(geom, t0, tmax=4.6):
    d = gen6w.build(geom)
    base = d.check(); bk = {_key(e) for e in base}
    need = sorted({(e[2], e[1], e[3]) for e in base if e[0] == 'no_carrier' and e[2][0] == 'A'})
    miss, opts = [], {}
    for pn, t, pos in need:
        n = 0
        for v in NB:
            q = tuple(a + b for a, b in zip(pos, v))
            for b, B in d.bodies.items():
                if not B.word[t]: continue
                loc = (q[0] - B.D[t],) + q[1:]
                if loc in B.cells: continue
                B.cells[loc] = ('G',); e = d.check(); del B.cells[loc]
                if any(_key(x) not in bk for x in e): continue
                if any(x[0] == 'no_carrier' and x[2] == pn and x[1] == t for x in e): continue
                n += 1
        opts[(pn, t)] = n
        if not n: miss.append((pn, t))
        if time.time() - t0 > tmax: return None, len(need)
    return miss, len(need)
if __name__ == '__main__':
    t0 = time.time()
    a = sys.argv[1:]
    if a[0] == 'tight':
        for s in a[1:]:
            i, r = map(int, s.split(':'))
            geom, sy = gen6w.tight6(i, bool(r)); gen6w.SYMG[id(geom)] = sy
            m, n = cover(geom, t0)
            print(s, 'needs', n, 'uncovered', m, '%.1fs' % (time.time() - t0), flush=True)
            if m is None: break
    else:
        for g in a:
            m, n = cover(gen6w.GEOMS[g], t0); print(g, 'needs', n, 'uncovered', m, '%.1fs' % (time.time() - t0))
