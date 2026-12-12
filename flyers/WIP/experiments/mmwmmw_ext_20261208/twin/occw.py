"""World occupancy per slot (cycle-0 frame) of the twin engines minus the two hosts, from snaps.csv.
O at tick t = E at tick t+6, rot180 about (y=Y2/2, z=Z2/2), x-2.  Saved: occw_Y2_Z2.pkl {slot: {cell: kind}}."""
import collections, sys, pickle
S = collections.defaultdict(dict)
for l in open('snaps.csv').read().split('\n')[1:]:
    if not l: continue
    t, x, y, z, c = map(int, l.split(',')); S[t][(x, y, z)] = c & 15
H0 = [p for p, c in S[0].items() if 15 <= p[0] <= 17 and 8 <= p[1] <= 9 and 11 <= p[2] <= 16 and c in (2, 6)]
def hostdx(t):
    for dx in range(0, 400):
        if all(S[t].get((p[0] + dx, p[1], p[2])) == S[0][p] for p in H0): return dx
DX = {t: hostdx(t) for t in S}
def occ(Y2, Z2, T=range(24, 540, 2)):
    out = collections.defaultdict(dict)
    for t in T:
        k = t // 12; s = (t % 12) // 2
        he = {(p[0] + DX[t], p[1], p[2]) for p in H0}
        for p, c in S[t].items():
            if p not in he: out[s][(p[0] - 4 * k, p[1], p[2])] = c
        ho = {(p[0] + DX[t + 6], p[1], p[2]) for p in H0}
        for p, c in S[t + 6].items():
            if p not in ho: out[s][(p[0] - 2 - 4 * k, Y2 - p[1], Z2 - p[2])] = c
    return dict(out)
if __name__ == '__main__':
    import time; t0 = time.time()
    Y2, Z2 = int(sys.argv[1]), int(sys.argv[2])
    o = occ(Y2, Z2); pickle.dump((H0, o), open(f'occw_{Y2}_{Z2}.pkl', 'wb')); print({s: len(v) for s, v in o.items()}, '%.1fs' % (time.time() - t0))

_feas = {}
def feasible(Y2, Z2, T=range(24, 240, 2)):
    """no E block touches or overlaps an O block in the snapshot run."""
    if (Y2, Z2) in _feas: return _feas[(Y2, Z2)]
    ok = True
    for t in T:
        e = set(S[t])
        for (x, y, z) in S[t + 6]:
            q = (x - 2, Y2 - y, Z2 - z)
            if q in e or any((q[0]+a, q[1]+b, q[2]+c) in e for a, b, c in ((1,0,0),(-1,0,0),(0,1,0),(0,-1,0),(0,0,1),(0,0,-1))):
                ok = False; break
        if not ok: break
    _feas[(Y2, Z2)] = ok
    return ok
