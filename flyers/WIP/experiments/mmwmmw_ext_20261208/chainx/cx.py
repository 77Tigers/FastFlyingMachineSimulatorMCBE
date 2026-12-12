"""Open push-then-pull mmwmmw chain driven by two towers (extension idea, 2026-12-09).
Chain X0 -> X1 -> ... -> X{n-1}: body i has class (c0 + i) % 3 and carries its predecessor's runs (tight chain link:
its core touches the predecessor's free column).  The head needs nothing from a predecessor.  The tail's runs must be
carried in their f+5 slot by a body resting at f: towers W{t+1} and W{t+4} (rests r+1 / r+4 of the tail class t).
python cx.py [N] [CAP]     env CHAIN (json of chain4 style), IDX, XS (comma list per body), V, R, FIRST, MINLOAD"""
import sys, os, time, json, collections, pickle, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / 'ptp'))
from gen2 import build, comps, man, route
from spacetime_route import _key
from spacetime import nb
T0 = time.time()
N = int(sys.argv[1]) if len(sys.argv) > 1 else 3; cap = int(sys.argv[2]) if len(sys.argv) > 2 else 30
here = pathlib.Path(__file__).resolve().parent
js = json.load(open(os.environ.get('CHAIN', str(here.parent / 'ptp' / 'chain4.json'))))
sp, A, (cy2, cz2) = js[int(os.environ.get('IDX', 0))]
def r90(c):
    Y, Z = 2 * c[0] - cy2, 2 * c[1] - cz2; Y, Z = -Z, Y
    return ((Y + cy2) // 2, (Z + cz2) // 2)
segs = [[tuple(tuple(c) for c in a) for a in A]]
while sum(map(len, segs)) < N: segs.append([tuple(r90(c) for c in a) for a in segs[-1]])
bodies = [b for s in segs for b in s][:N]
xs = [int(v) for v in os.environ.get('XS', ','.join(['0'] * N)).split(',')]
C0 = int(os.environ.get('C0', 0))
geom = [(f'X{i}', (C0 + i) % 3, 'S' if i % 2 == 0 else 'H', P, Q, xs[i], K) for i, (P, Q, K, S) in enumerate(bodies)]
tail = (C0 + N - 1) % 3
def tword(rest): return tuple(0 if t in (rest, (rest + 1) % 6) else 1 for t in range(6))   # rests at rest, rest+1
# a run fired at f needs a carrier moving at f-1 and resting at f (its f+5 slot): a tower resting at f, f+1.
# The tail fires at tail+1 and tail+4 (different parities), so one tower has an odd window (twin engines).
TWW = {'TA': tword((tail + 1) % 6), 'TB': tword((tail + 4) % 6)}
TMAT = json.loads(os.environ.get('TMAT', '{"TA": "H", "TB": "H"}'))
def design():
    d = build(geom)
    for t, w in TWW.items(): d.body(t, w, TMAT[t])
    return d
d = design()
e = d.check(); hard = collections.Counter(x[0] for x in e if x[0] != 'no_carrier')
print('towers', {t: ''.join('m' if x else 'w' for x in w) for t, w in TWW.items()}, 'skeleton', dict(hard), flush=True)
if hard: print([x for x in e if x[0] != 'no_carrier'][:6]); sys.exit()
need = {(x[2], x[1]) for x in e if x[0] == 'no_carrier'}
# candidates: one added cell per (body, cell), kept if it adds no new hard error; records the needs it serves
basekeys = {_key(x) for x in e}
lanes = {g[0]: [g[3], g[4]] for g in geom}
def near_keys(b):
    if b.startswith('T'): return lanes[f'X{N - 1}']
    i = int(b[1:]); ks = [c[1:] for c in d.bodies[b].cells] + lanes[b]
    for j in (i - 1, i + 1):
        if 0 <= j < N: ks += lanes[f'X{j}']
    return ks
YR = int(os.environ.get('YR', 2)); XR = int(os.environ.get('XR', 3)); OWN = int(os.environ.get('OWNR', 3))
cand = {}
for b in list(d.bodies):
    ks = near_keys(b); own = [c[1:] for c in d.bodies[b].cells] or ks
    xs_ = [c[0] for B in d.bodies.values() for c in B.cells]
    for x in range(min(xs_) - XR, max(xs_) + XR + 1):
        for y in range(min(k[0] for k in ks) - YR, max(k[0] for k in ks) + YR + 1):
            for z in range(min(k[1] for k in ks) - YR, max(k[1] for k in ks) + YR + 1):
                p = (x, y, z)
                if any(p in B.cells for B in d.bodies.values()): continue
                if min(abs(y - k[0]) + abs(z - k[1]) for k in own) > OWN: continue
                d.bodies[b].cells[p] = ('G',); e2 = d.check(); del d.bodies[b].cells[p]
                if any(_key(q) not in basekeys for q in e2): continue
                cand[(b, p)] = need - {(q[2], q[1]) for q in e2 if q[0] == 'no_carrier'}
    if time.time() - T0 > 4.0: print('candidate time out at', b); break
print('cand', len(cand), collections.Counter(b for b, p in cand), '%.1fs' % (time.time() - T0), flush=True)
pickle.dump((geom, TWW, cand), open(f'cx{N}_cand.pkl', 'wb'))
