"""Carriers-only skeleton of a gen6w screw with candidates limited to (y, z) Manhattan distance <= R of the body's own
template cells (a compact skeleton is cheaper to join).  Uses the cached candidates GEOM_cand.pkl.  One run < 5 s.
usage: CORE=rb python compact6.py GEOM R [--minload] [--out F.pkl]"""
import sys, os, pickle, time
sys.path.insert(0, '../ptp'); sys.path.insert(0, '../hring')
import gen6w, gen2
t0 = time.time(); a = sys.argv; g, R = a[1], int(a[2])
OUT = a[a.index('--out') + 1] if '--out' in a else f'{g}_c{R}.pkl'
d = gen6w.build(gen6w.GEOMS[g]); Sy, Sz = gen6w.SYMS[g]
def tie(b, c):
    k = int(b[1]); dx = gen6w.DXS(k) if b[0] == 'A' else -gen6w.DXS(k)
    return (('B' if b[0] == 'A' else 'A') + b[1:], (c[0] + dx, Sy - c[1], Sz - c[2]))
cand = pickle.load(open(f'{g}_cand.pkl', 'rb'))
own = {b: list(B.cells) for b, B in d.bodies.items()}
sub = {(b, c): v for (b, c), v in cand.items() if min(abs(c[1] - q[1]) + abs(c[2] - q[2]) for q in own[b]) <= R}
print('cand', len(cand), '->', len(sub), flush=True)
sol = gen2.route(d, {}, budget=max(0.5, 4.6 - (time.time() - t0)), conn=False, cand=sub, tie=tie, minload='--minload' in a, verbose=False)
if not sol: print('infeasible / timeout', '%.1fs' % (time.time() - t0)); sys.exit()
L = d.loads(); print({b: len(B.cells) for b, B in d.bodies.items()}, 'pieces', gen2.comps(d), 'maxload', max(v[0] + v[1] for v in L.values()),
      'errors', len(d.check()), '%.1fs' % (time.time() - t0))
pickle.dump(d, open(OUT, 'wb'))
