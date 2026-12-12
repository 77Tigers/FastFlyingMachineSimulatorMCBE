"""Power options for the push-then-pull skeleton: every (body, slot-0 cell) where one RB powers a set of pistons
exactly at their fire slots, adds no hard error and no wrong power.  python pow1.py -> pow1.pkl {(b, cell): set}"""
import sys, time, collections, pickle
from ptp1 import *
T0 = time.time()
d, con = skeleton()
e0 = d.check(); off0 = {x[2] for x in e0 if x[0] == 'power'}
hard0 = collections.Counter(x[0] for x in e0 if x[0] not in ('no_carrier', 'power'))
opts = {}
for b, B in d.bodies.items():
    cells = set()
    for p in d.pistons:
        for t in range(6):
            w = p.P[t]
            for q in nb(w): cells.add((q[0] - B.D[t], q[1], q[2]))
    for c in sorted(cells - set(B.cells)):
        B.cells[c] = ('R',); e = d.check(); del B.cells[c]
        if collections.Counter(x[0] for x in e if x[0] not in ('no_carrier', 'power')) != hard0: continue
        pw = [x for x in e if x[0] == 'power']
        if any(x[2] not in off0 or x[3] != 'off' for x in pw): continue
        fixed = off0 - {x[2] for x in pw}
        if fixed: opts[(b, c)] = fixed
print(len(opts), '%.1fs' % (time.time() - T0))
by = collections.defaultdict(list)
for k, v in opts.items(): by[frozenset(v)].append(k)
for v, ks in sorted(by.items(), key=lambda x: -len(x[0])): print(sorted(v), ks[:6], len(ks))
pickle.dump(opts, open('pow1.pkl', 'wb'))
