"""Split-lane plate: all four lanes around one column N = (0,0): P pusher (1,0) contact x0, P sticky (0,1) pulled
x0-4, Q pusher (-1,0) contact x0, Q sticky (0,-1) pulled x0-4 (lane signs set by LANES).  All four pistons sit at
x0-1 when they fire, so one RB at (x0-1, N) powers them.  Hubs (x0, N) and (x0-4, N) join the contacts in pairs;
the bridge between the hubs is searched by BFS over checker-clean cells (victim alone).
python split.py v [extra cells as x,y,z ...]"""
import sys, pathlib, itertools
from collections import deque
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[5] / 'tools'))
from spacetime import Design, nb
from cross import word
LANES = ((1, 0), (0, 1), (-1, 0), (0, -1))
def plate(v, x0=0, d=None, name='V', mat='S', off=(0, 0, 0), lanes=LANES, extra=(), rb=True, bridge=False):
    d = d or Design()
    d.body(name, word(v), mat); b = d.bodies[name]
    o = lambda x, y, z: (x + off[0], y + off[1], z + off[2])
    (py, pz), (sy, sz), (qy, qz), (ty, tz) = lanes
    d.glue(name, o(x0, py, pz), o(x0 - 4, sy, sz), o(x0, qy, qz), o(x0 - 4, ty, tz), o(x0, 0, 0), o(x0 - 4, 0, 0))
    if rb: d.rb(name, o(x0 - 1, 0, 0))
    for c in extra: d.glue(name, o(*c))
    if bridge:     # column 2u (u = P pusher lane) from x0 down to x0-4, then the lane cell behind the pusher
        for x in range(x0 - 4, x0 + 1): d.glue(name, o(x, 2 * py, 2 * pz))
        d.glue(name, o(x0 - 4, py, pz))
    f1, f2 = (v + 1) % 6, (v + 4) % 6
    D = b.D
    d.piston(name + 'Pa', False, f1, o(x0 + D[f1] - 1, py, pz), name)
    d.piston(name + 'Pb', True, f1, o(x0 - 4 + D[f1] + 3, sy, sz), name)
    d.piston(name + 'Qa', False, f2, o(x0 + D[f2] - 1, qy, qz), name)
    d.piston(name + 'Qb', True, f2, o(x0 - 4 + D[f2] + 3, ty, tz), name)
    return d
def hard(d): return [x for x in d.check() if x[0] not in ('no_carrier',)]
if __name__ == '__main__':
    v = int(sys.argv[1]); extra = [tuple(map(int, a.split(','))) for a in sys.argv[2:]]
    d = plate(v, extra=extra)
    print('hard', hard(d)); d.report()
    if not extra:
        # BFS for the shortest clean bridge from hub (0,0,0) to hub (-4,0,0)
        ok = {}
        box = [(x, y, z) for x in range(-6, 3) for y in range(-3, 4) for z in range(-3, 4)]
        for c in box:
            dd = plate(v, extra=[c]) if c not in d.bodies['V'].cells else None
            if dd is not None and not hard(dd): ok[c] = True
        prev = {(0, 0, 0): None}; dq = deque([(0, 0, 0)]); end = None
        while dq:
            p = dq.popleft()
            if p == (-4, 0, 0): end = p; break
            for q in nb(p):
                if q in prev: continue
                if q == (-4, 0, 0) or q in ok: prev[q] = p; dq.append(q)
        path = []
        while end is not None: path.append(end); end = prev[end]
        print('clean cells', len(ok), 'bridge', path[::-1])
