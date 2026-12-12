"""frontsingle.py with tower words (mmmmww class) and backtracking: twelve 2-cell front bodies (RB beside one sticky
at its fire slot + one glue cell), each a tower word, the whole design checker-clean.  Stickies with the fewest
options go first; each choice is kept only if the design stays clean.  2-fold symmetry is not imposed here.
usage: python frontsingle_t.py OUT.pkl [--opts PART]   (each run < 5 s: --opts 0 / 1 cache the options of half the
stickies in fst_opts.pkl, then a run without --opts backtracks)"""
import sys, pickle, copy, time
import v1add
from spacetime import nb, sx
from drive import E
from v1 import HERE
t0 = time.time()
d0 = pickle.load(open(HERE / 'nofrontrb.pkl', 'rb'))
P = {p.name: p for p in d0.instantiate()}
need = {e[2]: e[1] for e in d0.check() if e[0] == 'power'}
TW = ['mmmmww', 'mmmwwm', 'mmwwmm', 'mwwmmm', 'wwmmmm', 'wmmmmw']
W = lambda s: tuple(1 if c == 'm' else 0 for c in s)
base = set(E(d0))
def add(d, s, o):
    n = 'F_' + s; d.body(n, W(o[0]), o[1]); d.rb(n, o[2]); d.glue(n, o[3])
def clean(d, ss):
    e = set(E(d))
    return not (e - base) and not any(f"'{s}'" in x for x in e for s in ss)
import os
OPTF = HERE / 'fst_opts.pkl'
opts = pickle.load(open(OPTF, 'rb')) if OPTF.exists() else {}
if '--opts' in sys.argv:
    part = int(sys.argv[sys.argv.index('--opts') + 1]); todo = sorted(need)[part * 6:(part + 1) * 6]
    for s in todo:
        f = need[s]; pos = P[s].P[f]; front = sx(pos, P[s].face); opts[s] = []
        for ws in TW:
            w = W(ws); D = [sum(w[:t]) for t in range(7)]
            for q in nb(pos):
                if q == front: continue
                r = sx(q, -D[f])
                for g in nb(r):
                    for m in 'HS':
                        d = copy.deepcopy(d0); add(d, s, (ws, m, r, g))
                        if clean(d, [s]): opts[s].append((ws, m, r, g))
    pickle.dump(opts, open(OPTF, 'wb')); print('options', {s: len(opts[s]) for s in todo}, '%.1fs' % (time.time() - t0)); sys.exit()
order = sorted(need, key=lambda s: len(opts[s]))
print({s: len(opts[s]) for s in order}, '%.1fs' % (time.time() - t0), flush=True)
best = [None]
def rec(i, d, done):
    if time.time() - t0 > 4.6: return False
    if i == len(order): best[0] = d; return True
    s = order[i]
    for o in opts[s]:
        d2 = copy.deepcopy(d); add(d2, s, o)
        if clean(d2, done + [s]):
            if rec(i + 1, d2, done + [s]): return True
    return False
ok = rec(0, d0, [])
if not ok: print('no full cover (or budget)', '%.1fs' % (time.time() - t0)); sys.exit()
d = best[0]; pickle.dump(d, open(sys.argv[1], 'wb'))
from collections import Counter
for n, B in sorted(d.bodies.items()):
    if n.startswith('F_'): print(n, ''.join('m' if w else 'w' for w in B.word), B.mat, dict(B.cells))
L = d.loads(); print(Counter(x[0] for x in d.check()), 'max load', max(v[0] + v[1] for v in L.values()), '%.1fs' % (time.time() - t0))
