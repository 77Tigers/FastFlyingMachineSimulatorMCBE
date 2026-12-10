"""Lower the load of a joined screw design with the CP-SAT router (connectivity on, sigma tie, minload), warm-started
from it: candidates = free cells (free6.py on the skeleton) within R of the body's current cells, hint = its cells.
One run < 5 s.  usage: python improve6.py CUR.pkl GEOM --skel SKEL.pkl [--R 1] [--cap N] [--out F.pkl]"""
import sys, pickle, time
sys.path.insert(0, '../ptp'); sys.path.insert(0, '../hring')
import gen6w, gen2
from spacetime_route import route
t0 = time.time(); a = sys.argv; cur, geom = a[1], a[2]
skf = a[a.index('--skel') + 1]; R = int(a[a.index('--R') + 1]) if '--R' in a else 1
CAP = int(a[a.index('--cap') + 1]) if '--cap' in a else None
OUT = a[a.index('--out') + 1] if '--out' in a else cur
dc = pickle.load(open(cur, 'rb')); d = pickle.load(open(skf, 'rb')); Sy, Sz = gen6w.SYMS[geom]
def tie(b, c):
    k = int(b[1]); dx = gen6w.DXS(k) if b[0] == 'A' else -gen6w.DXS(k)
    return (('B' if b[0] == 'A' else 'A') + b[1:], (c[0] + dx, Sy - c[1], Sz - c[2]))
man = lambda p, q: sum(abs(u - v) for u, v in zip(p, q))
cand, hint = {}, {}
for b in ('A0', 'A1', 'A2'):
    _, free = pickle.load(open(f'FREE_{skf[:-4]}_{b}.pkl', 'rb'))
    curc = set(dc.bodies[b].cells); add = curc - set(d.bodies[b].cells)
    for c in free | add:
        if c in d.bodies[b].cells or min(man(c, q) for q in curc) > R: continue
        cand[(b, c)] = set(); bb, cc = tie(b, c); cand[(bb, cc)] = set()
    hint[b] = add; bb = 'B' + b[1:]; hint[bb] = {tie(b, c)[1] for c in add}
print('cand', len(cand), '%.1fs' % (time.time() - t0), flush=True)
sol = route(d, {}, budget=max(0.5, 4.7 - (time.time() - t0)), conn=True, cand=cand, tie=tie, minload=True, hint=hint,
            verbose=False, **({'maxload': CAP} if CAP else {}))
if not sol: print('no solution', '%.1fs' % (time.time() - t0)); sys.exit()
L = d.loads(); print({b: len(B.cells) for b, B in d.bodies.items()}, 'components', gen2.comps(d), 'maxload',
      max(v[0] + v[1] for v in L.values()), 'errors', len(d.check()), '%.1fs' % (time.time() - t0))
pickle.dump(d, open(OUT, 'wb'))
