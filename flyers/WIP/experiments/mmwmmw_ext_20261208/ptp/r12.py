"""Route a chain12 geometry (12-ring, rot90 symmetry, push-then-pull) with gen2's two-phase routing; candidates are
computed on segment 0 (X0..X2) and mapped to the other segments.  python r12.py INDEX [R] [CAP] [XS=x0,x1,x2]"""
import sys, os, time, json, collections, pickle
from gen2 import build, comps, man, cands_near, route, nb
T0 = time.time()
idx = int(sys.argv[1]); R = int(sys.argv[2]) if len(sys.argv) > 2 else 2; cap = int(sys.argv[3]) if len(sys.argv) > 3 else 20
xs = [int(v) for v in (sys.argv[4] if len(sys.argv) > 4 else '0,0,0').split(',')]
sp, A, (cy2, cz2) = json.load(open(os.environ.get('CHAIN', 'chain4.json')))[idx]
def r90(c):
    Y, Z = 2 * c[0] - cy2, 2 * c[1] - cz2; Y, Z = -Z, Y
    return ((Y + cy2) // 2, (Z + cz2) // 2)
segs = [[tuple(tuple(c) for c in a) for a in A]]
for s in range(3): segs.append([tuple(r90(c) for c in a) for a in segs[-1]])
geom = []
for s, seg in enumerate(segs):
    for k, (P, Q, K, S) in enumerate(seg):
        i = 3 * s + k
        geom.append((f'X{i}', k, 'S' if i % 2 == 0 else 'H', P, Q, xs[k], K))
d = build(geom); e = d.check()
hard = collections.Counter(x[0] for x in e if x[0] != 'no_carrier'); print('skeleton', dict(hard), '%.1fs' % (time.time() - T0), flush=True)
if hard: print([x for x in e if x[0] != 'no_carrier'][:6]); sys.exit()
# materials alternate (period 2) and classes repeat (period 3): only rot180 (X_i -> X_{i+6}) keeps both
T90 = bool(os.environ.get('T90')); SH = 3 if T90 else 6
im = (lambda c: (c[0],) + r90(c[1:])) if T90 else (lambda c: (c[0],) + r90(r90(c[1:])))
tie = lambda b, c: (f'X{(int(b[1:]) + SH) % 12}', im(c))
pm = lambda nm: 'X' + str((int(nm[1:-2]) + SH) % 12) + nm[-2:]
cand = {}
for k in range(SH):
    b = f'X{k}'; B = d.bodies[b]; cs = list(B.cells)
    XR = int(os.environ.get('XR', 4)); bx = tuple((min(c[i] for c in cs) - (XR if i == 0 else 3), max(c[i] for c in cs) + (XR if i == 0 else 3)) for i in range(3))
    # neighbours in the ring: X11 and X1 for X0 etc.; cands_near uses own cells only for non-6 rings -> pass lanes via geom
    loc = [geom[(k + j) % 12] for j in range(-2, 3)]
    c0 = cands_near(build(loc), b, bx, loc, int(os.environ.get('NEAR', 2)))
    for kk, v in c0.items():
        for s in range(12 // SH):
            cand[kk] = v; kk = tie(*kk); v = {(pm(nm), t) for nm, t in v}
print('cand', len(cand), '%.1fs' % (time.time() - T0), flush=True)
ML = int(os.environ.get('MAXLOAD', 0)) or None
sol = route(d, {}, budget=1.0, conn=False, cand=cand, verbose=bool(os.environ.get('V')), tie=tie, maxload=ML)
if not sol: print('nocon infeasible'); sys.exit()
print('nocon', {b: len(v) for b, v in sol.items() if b in ('X0', 'X1', 'X2')}, '%.1fs' % (time.time() - T0), flush=True)
sub = {(b, c): v for (b, c), v in cand.items() if min(man(c, q) for q in list(sol[b]) + list(d.bodies[b].cells)) <= R}
d = build(geom)
sol2 = route(d, {}, budget=max(0.5, 4.8 - (time.time() - T0)), conn=('lazy' if os.environ.get('LAZY') else True) if not os.environ.get('CONNB') else os.environ['CONNB'].split(','), cand=sub,
             caps={b: cap for b in d.bodies}, verbose=bool(os.environ.get('V')), hint=sol, tie=tie, first=bool(os.environ.get('FIRST')), maxload=ML)
print('route', sol2 and {k: len(v) for k, v in sol2.items() if k in ('X0', 'X1', 'X2')}, '%.1fs' % (time.time() - T0))
if sol2:
    cc = comps(d)
    print({b: len(B.cells) for b, B in d.bodies.items() if b in ('X0', 'X1', 'X2')}, collections.Counter(x[0] for x in d.check()), 'components', {b: cc[b] for b in ('X0', 'X1', 'X2')})
    L = d.loads(); print('max load', max(v[0] + v[1] for v in L.values()))
    pickle.dump(d, open(f'r12_{idx}_{cap}.pkl', 'wb'))
