"""Which carrier needs of a gen6w skeleton have no candidate cell (cands_near), per piston and slot.
usage: python need.py GEOM   (env NEAR, EXT as gen2)"""
import sys, os, time, collections
import gen6w, gen2
g = sys.argv[1]; geom = gen6w.GEOMS[g]
t0 = time.time()
d = gen6w.build(geom)
need = {(e[2], e[1]) for e in d.check() if e[0] == 'no_carrier'}
cov = collections.Counter()
ext = int(os.environ.get('EXT', 3))
for b, B in d.bodies.items():
    if b[0] == 'B': continue
    cs = list(B.cells)
    cs = cs if not gen2.os.environ.get('GBOX') else [c for BB in d.bodies.values() for c in BB.cells]
    bx = tuple((min(c[i] for c in cs) - (4 if i == 0 else ext), max(c[i] for c in cs) + (4 if i == 0 else ext)) for i in range(3))
    for (bb, c), v in gen6w.cands_near(d, b, bx, geom, int(os.environ.get('NEAR', 3))).items():
        for n in v:
            cov[n] += 1
            pm = ('B' if n[0][0] == 'A' else 'A') + n[0][1:]; cov[(pm, (n[1] + 3) % 6)] += 1
        if time.time() - t0 > 4.5: break
miss = sorted(n for n in need if cov[n] == 0)
# symmetry check of the skeleton
img = lambda c: (c[0], gen6w.SYMS[g][0] - c[1], gen6w.SYMS[g][1] - c[2])
asym = [(b, c) for b, B in d.bodies.items() if b[0] == 'A' for c, k in B.cells.items() if d.bodies['B' + b[1:]].cells.get(img(c)) != k]
print('asymmetric cells', asym)
print('needs', len(need), 'uncovered', miss, '%.1fs' % (time.time() - t0))
