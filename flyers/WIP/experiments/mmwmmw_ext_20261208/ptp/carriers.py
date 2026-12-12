"""Who can carry what at the corner: candidates (single added cells that stay checker-clean) of the bodies
around one corner of a chain12 ring, on the core-only design, grouped by the (piston, slot) needs they serve.
python carriers.py INDEX BODIES [NEAR]   (BODIES e.g. X10,X11,X0)"""
import sys, os, time, json, collections
from gen2 import build, cands_near
T0 = time.time()
idx = int(sys.argv[1]); bs = sys.argv[2].split(','); near = int(sys.argv[3]) if len(sys.argv) > 3 else 3
sp, A, (cy2, cz2) = json.load(open(os.environ.get('CHAIN', 'chain4.json')))[idx]
def r90(c):
    Y, Z = 2 * c[0] - cy2, 2 * c[1] - cz2; Y, Z = -Z, Y
    return ((Y + cy2) // 2, (Z + cz2) // 2)
segs = [[tuple(tuple(c) for c in a) for a in A]]
for s in range(3): segs.append([tuple(r90(c) for c in a) for a in segs[-1]])
geom = [(f'X{3 * s + j}', j, 'S' if (3 * s + j) % 2 == 0 else 'H', P, Q, 0, K) for s, seg in enumerate(segs) for j, (P, Q, K, S) in enumerate(seg)]
d = build(geom)
by = collections.defaultdict(set)
for b in bs:
    cs = list(d.bodies[b].cells)
    bx = tuple((min(c[i] for c in cs) - (4 if i == 0 else 3), max(c[i] for c in cs) + (4 if i == 0 else 3)) for i in range(3))
    for (bb, p), v in cands_near(d, b, bx, geom, near).items():
        for need in v: by[need].add(bb)
    print(b, 'done %.1fs' % (time.time() - T0), flush=True)
for need in sorted(by, key=lambda n: (n[0], n[1])):
    if any(need[0].startswith(b) for b in bs): print(need, sorted(by[need]))
