"""Coordinate descent on a routed chain12 ring: rip the pair X_k, X_{k+6} (rot180 images) down to its core and re-route
it with every other body fixed (flow connectivity, minimum cells or MINLOAD).  Overwrites PKL only if the pair gets
smaller (or its max load drops) and the whole design stays checker-clean and connected.
python rip12m.py PKL INDEX K1,K2 [CAP]  (several pairs at once)      (INDEX = chain4.json geometry the PKL was built from; env OWNR, NEAR, XR,
CAPK = per-type cell caps in K order, MAXLOAD = hard cap on the ripped bodies' model load)"""
import sys, os, time, json, collections, pickle
from gen2 import build, comps, cands_near, route
T0 = time.time()
pk, idx, ks = sys.argv[1], int(sys.argv[2]), [int(v) for v in sys.argv[3].split(',')]; cap = int(sys.argv[4]) if len(sys.argv) > 4 else 40
sp, A, (cy2, cz2) = json.load(open(os.environ.get('CHAIN', 'chain4.json')))[idx]
def r90(c):
    Y, Z = 2 * c[0] - cy2, 2 * c[1] - cz2; Y, Z = -Z, Y
    return ((Y + cy2) // 2, (Z + cz2) // 2)
segs = [[tuple(tuple(c) for c in a) for a in A]]
for s in range(3): segs.append([tuple(r90(c) for c in a) for a in segs[-1]])
xs = [int(v) for v in os.environ.get('XS', '0,0,0').split(',')]
geom = [(f'X{3 * s + j}', j, 'S' if (3 * s + j) % 2 == 0 else 'H', P, Q, xs[j], K) for s, seg in enumerate(segs) for j, (P, Q, K, S) in enumerate(seg)]
core = build(geom)
T90 = bool(os.environ.get('T90'))   # rot90 tie (geometry only: materials alternate, the checker re-validates)
SH = 3 if T90 else 6
im = (lambda c: (c[0],) + r90(c[1:])) if T90 else (lambda c: (c[0],) + r90(r90(c[1:])))
tie = lambda b, c: (f'X{(int(b[1:]) + SH) % 12}', im(c))
pm = lambda nm: 'X' + str((int(nm[1:-2]) + SH) % 12) + nm[-2:]
d = pickle.load(open(pk, 'rb'))
pair = [f'X{(k + SH * j) % 12}' for j in range(12 // SH) for k in ks]
def mload(d, bs): 
    L = d.loads(); return max(v[0] + v[1] for (b, t), v in L.items() if b in bs)
before = {b: len(d.bodies[b].cells) for b in pair}; lb = mload(d, pair)
old = {b: dict(d.bodies[b].cells) for b in pair}
for b in pair: d.bodies[b].cells = dict(core.bodies[b].cells)
cand = {}
XR = int(os.environ.get('XR', 3))
for k in ks:
    b = f'X{k}'; cs = list(old[b])
    bx = tuple((min(c[i] for c in cs) - (XR if i == 0 else 2), max(c[i] for c in cs) + (XR if i == 0 else 2)) for i in range(3))
    c0 = cands_near(d, b, bx, geom, int(os.environ.get('NEAR', 2)))
    for kk, v in c0.items():
        for j in range(12 // SH): cand[kk] = v; kk = tie(*kk); v = {(pm(nm), t) for nm, t in v}
print('cand', len(cand), '%.1fs' % (time.time() - T0), flush=True)
capk = dict(zip(ks, [int(v) for v in os.environ['CAPK'].split(',')])) if os.environ.get('CAPK') else {}
hint = {b: [c for c in old[b] if c not in core.bodies[b].cells] for b in pair}
sol = route(d, {}, budget=max(0.5, 4.8 - (time.time() - T0)), conn=False if os.environ.get('CONN') == '0' else 'lazy' if os.environ.get('LAZY') else pair, cand=cand, caps={b: capk.get(int(b[1:]) % SH, cap) for b in pair}, maxload=int(os.environ.get('MAXLOAD', 0)) or None,
            verbose=bool(os.environ.get('V')), hint=hint, tie=tie, minload=bool(os.environ.get('MINLOAD')), first=bool(os.environ.get('FIRST')))
if not sol:
    print('no route', '%.1fs' % (time.time() - T0)); sys.exit()
after = {b: len(d.bodies[b].cells) for b in pair}; la = mload(d, pair); cc = comps(d)
ok = not d.check() and all(v == 1 for v in cc.values())
print('pair', pair, 'cells', before, '->', after, 'load', lb, '->', la, 'clean+connected', ok, '%.1fs' % (time.time() - T0))
if os.environ.get('DUMP'): pickle.dump(d, open(os.environ['DUMP'], 'wb'))
if ok and (os.environ.get('ACCEPT') or sum(after.values()) < sum(before.values()) or la < lb):
    pickle.dump(d, open(pk, 'wb')); L = d.loads(); print('saved; max load all', max(v[0] + v[1] for v in L.values()))
