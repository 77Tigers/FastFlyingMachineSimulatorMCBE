"""Free cells of a screw design: positions where one glue cell of body A_k (with its image on B_k, gen6w sigma) adds no
checker error.  Cached per body (each run one body, < 5 s): FREE_tag_body.pkl.
usage: python free6.py TAG.pkl GEOM BODY [--margin X Y] [--part I N]  (parts merge into the cache; stop at 4.5 s)"""
import sys, pickle, time
sys.path.insert(0, '../ptp')
import gen6w
from spacetime_route import _key
t0 = time.time()
src, geom, body = sys.argv[1], sys.argv[2], sys.argv[3]
mx, my = (int(sys.argv[sys.argv.index('--margin') + 1]), int(sys.argv[sys.argv.index('--margin') + 2])) if '--margin' in sys.argv else (4, 2)
d = pickle.load(open(src, 'rb'))
Sy, Sz = gen6w.SYMS[geom]
def mirror(name, c):
    k = int(name[1]); dx = gen6w.DXS(k) if name[0] == 'A' else -gen6w.DXS(k)
    return ('B' if name[0] == 'A' else 'A') + name[1:], (c[0] + dx, Sy - c[1], Sz - c[2])
allc = [c for B in d.bodies.values() for c in B.cells]
box = [(min(c[i] for c in allc) - (mx if i == 0 else my), max(c[i] for c in allc) + (mx if i == 0 else my)) for i in range(3)]
base = {_key(e) for e in d.check()}
B = d.bodies[body]; m, _ = mirror(body, (0, 0, 0)); Bm = d.bodies[m]
import os
PI, PN = (int(sys.argv[sys.argv.index('--part') + 1]), int(sys.argv[sys.argv.index('--part') + 2])) if '--part' in sys.argv else (0, 1)
out = f'FREE_{src[:-4]}_{body}.pkl'
free = pickle.load(open(out, 'rb'))[1] if PI > 0 and os.path.exists(out) else set()
xs = list(range(box[0][0], box[0][1] + 1)); xs = xs[PI * len(xs) // PN:(PI + 1) * len(xs) // PN]
for x in xs:
    for y in range(box[1][0], box[1][1] + 1):
        for z in range(box[2][0], box[2][1] + 1):
            c = (x, y, z)
            if c in B.cells: continue
            _, c2 = mirror(body, c)
            if c2 in Bm.cells: continue
            B.cells[c] = ('G',); Bm.cells[c2] = ('G',)
            e = d.check()
            del B.cells[c]; del Bm.cells[c2]
            if all(_key(q) in base for q in e): free.add(c)
    if time.time() - t0 > 4.5: print('timeout at x', x); break
pickle.dump((box, free), open(out, 'wb'))
print(body, 'part', PI, PN, 'x', xs[0], xs[-1], 'box', box, 'free', len(free), '%.1fs' % (time.time() - t0))
