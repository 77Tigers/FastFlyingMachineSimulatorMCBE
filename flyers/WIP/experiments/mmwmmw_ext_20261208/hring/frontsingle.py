"""PL19 ring without its six front RBs (12 cells, load 18) + one small front body per ring sticky (RB beside the sticky at its fire slot + one glue cell), word from the
wmwmmm class (--tower: mmmmww class), chosen greedily so the whole design stays checker-clean.
usage: python frontsingle.py OUT.pkl [--tower]"""
import sys, pickle, copy, itertools, time
import v1add
from spacetime import nb, sx
from drive import E
t0 = time.time()
from v1 import HERE
d = pickle.load(open(HERE.parent / 'ptp' / 'pl19_six.pkl', 'rb'))   # the PL19 ring (13 cells per body)
for b in d.bodies.values():   # drop each body's front RB (the one powering its two stickies): 12 cells, load 18
    del b.cells[max(c for c, k in b.cells.items() if k[0] == 'R')]
pickle.dump(d, open(HERE / 'nofrontrb.pkl', 'wb'))
need = {e[2]: e[1] for e in d.check() if e[0] == 'power'}
P = {p.name: p for p in d.instantiate()}
CLASS = ['wmwmmm', 'mwmmmw', 'wmmmwm', 'mmmwmw', 'mmwmwm', 'mwmwmm']
if '--tower' in sys.argv: CLASS = ['mmmmww', 'mmmwwm', 'mmwwmm', 'mwwmmm', 'wwmmmm', 'wmmmmw']   # mmmmww class (towers)
if '--all' in sys.argv: CLASS = [''.join(w) for w in itertools.product('mw', repeat=6) if w.count('m') == 4]
W = lambda s: tuple(1 if c == 'm' else 0 for c in s)
ORDER = ['X1Pb', 'X4Pb', 'X2Qb', 'X5Qb'] if '--tower' in sys.argv else ['X2Qb', 'X5Qb']
for s in ORDER + sorted(n for n in need if n not in ORDER):
    f = need[s]; pos = P[s].P[f]; front = sx(pos, P[s].face); done = False
    base = set(E(d))
    for ws in CLASS:
        w = W(ws); D = [sum(w[:t]) for t in range(7)]
        for q in nb(pos):
            if q == front: continue
            r = sx(q, -D[f])
            for g in nb(r):
                for m in 'HS':
                    d2 = copy.deepcopy(d); n = 'F_' + s
                    d2.body(n, w, m); d2.rb(n, r); d2.glue(n, g)
                    e = set(E(d2))
                    if e - base: continue
                    if any(f"'{s}'" in x for x in e): continue
                    d = d2; done = True; print(s, ws, m, 'rb', r, 'glue', g); break
                if done: break
            if done: break
        if done: break
    if not done: print(s, 'FAILED')
from collections import Counter
e = d.check(); print(Counter(x[0] for x in e), 'time %.1f' % (time.time() - t0))
d.report()
pickle.dump(d, open(sys.argv[1], 'wb'))
