"""Route a split-lane ring (ringA.py output) with gen2: 12 push-then-pull bodies X0..X11, class i%3, material i%2,
rot180 tie X_i -> X_{i+6} (keeps class and material).  Candidates on a 5-body window per body of X0..X5, mapped.
python ra.py JSON INDEX [R] [CAP]      env SCAN=1: only report skeleton errors for every index; NEAR, XR, OWNR, V, FIRST, LAZY"""
import sys, os, time, json, collections, pickle, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / 'ptp'))
from gen2 import build, comps, man, cands_near, route
T0 = time.time()
js = json.load(open(sys.argv[1])); idx = int(sys.argv[2])
R = int(sys.argv[3]) if len(sys.argv) > 3 else 2; cap = int(sys.argv[4]) if len(sys.argv) > 4 else 20
xs = [int(v) for v in os.environ.get('XS', '0,0,0').split(',')]
def geom_of(entry):
    sp, A, cen = entry
    A = [tuple(tuple(c) for c in a) for a in A]; L = len(A)
    im = lambda c: (cen[0] - c[0], cen[1] - c[1])
    ring = A + [tuple(im(c) for c in a) for a in A]
    return [(f'X{i}', i % 3, 'S' if i % 2 == 0 else 'H', P, Q, xs[i % 3], K) for i, (P, Q, K) in enumerate(ring)]
if os.environ.get('SCAN'):
    good = []
    for i, e in enumerate(js):
        d = build(geom_of(e)); h = collections.Counter(x[0] for x in d.check() if x[0] != 'no_carrier')
        if not h: good.append(i)
        if time.time() - T0 > 4.5: break
    print('scanned', i + 1, 'clean', len(good), good[:40], '%.1fs' % (time.time() - T0)); sys.exit()
geom = geom_of(js[idx]); n = len(geom); SH = n // 2
d = build(geom); e = d.check()
hard = collections.Counter(x[0] for x in e if x[0] != 'no_carrier'); print('skeleton', dict(hard), '%.1fs' % (time.time() - T0), flush=True)
if hard: print([x for x in e if x[0] != 'no_carrier'][:6]); sys.exit()
cen = js[idx][2]
im = lambda c: (c[0], cen[0] - c[1], cen[1] - c[2])
tie = lambda b, c: (f'X{(int(b[1:]) + SH) % n}', im(c))
pm = lambda nm: 'X' + str((int(nm[1:-2]) + SH) % n) + nm[-2:]
cfile = f'cand_{pathlib.Path(sys.argv[1]).stem}_{idx}_{os.environ.get("XR", 4)}_{os.environ.get("YR", 3)}_{os.environ.get("NEAR", 2)}.pkl'
if os.path.exists(cfile): cand = pickle.load(open(cfile, 'rb'))
else:
    cand = {}
    XR = int(os.environ.get('XR', 4)); YR = int(os.environ.get('YR', 3))
    for k in range(SH):
        b = f'X{k}'; cs = list(d.bodies[b].cells)
        bx = tuple((min(c[i] for c in cs) - (XR if i == 0 else YR), max(c[i] for c in cs) + (XR if i == 0 else YR)) for i in range(3))
        loc = [geom[(k + j) % n] for j in range(-2, 3)]
        c0 = cands_near(build(loc), b, bx, loc, int(os.environ.get('NEAR', 2)))
        for kk, v in c0.items():
            cand[kk] = v; cand[tie(*kk)] = {(pm(nm), t) for nm, t in v}
    pickle.dump(cand, open(cfile, 'wb'))
    if os.environ.get('CANDONLY'): print('cand', len(cand), '%.1fs' % (time.time() - T0)); sys.exit()
print('cand', len(cand), '%.1fs' % (time.time() - T0), flush=True)
sol = route(d, {}, budget=float(os.environ.get('NB', 1.0)), conn=False, cand=cand, verbose=bool(os.environ.get('V')), tie=tie, minload=bool(os.environ.get('MINLOAD')))
if not sol: print('nocon infeasible', '%.1fs' % (time.time() - T0)); sys.exit()
dd = build(geom)
for b, ps in sol.items():
    for p in ps: dd.bodies[b].cells[p] = ('G',)
L = dd.loads()
print('nocon', [len(dd.bodies[f'X{k}'].cells) for k in range(SH)], 'load', max(v[0] + v[1] for v in L.values()), '%.1fs' % (time.time() - T0), flush=True)
if os.environ.get('NOCON'): pickle.dump(dd, open(f'ra_{idx}_nocon.pkl', 'wb')); sys.exit()
sub = {(b, c): v for (b, c), v in cand.items() if min(man(c, q) for q in list(sol[b]) + list(d.bodies[b].cells)) <= R}
d = build(geom)
sol2 = route(d, {}, budget=max(0.5, 4.8 - (time.time() - T0)), conn='lazy' if os.environ.get('LAZY') else True, cand=sub,
             caps={b: cap for b in d.bodies}, verbose=bool(os.environ.get('V')), hint=sol, tie=tie, first=bool(os.environ.get('FIRST')))
print('route', sol2 and [len(d.bodies[f'X{k}'].cells) for k in range(SH)], '%.1fs' % (time.time() - T0))
if sol2:
    cc = comps(d); L = d.loads()
    print(collections.Counter(x[0] for x in d.check()), 'components', [cc[f'X{k}'] for k in range(SH)], 'max load', max(v[0] + v[1] for v in L.values()))
    pickle.dump(d, open(f'ra_{idx}_{cap}.pkl', 'wb'))
