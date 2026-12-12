"""Greedy helper placement for a stripped ring: per pusher a 1-cell body of word wrot(f), else fix1 single cells."""
import sys, pickle, copy
import v1add
from v1 import wrot
from v1add import cand_cells, errset
from fix1 import tries
def W(s): return tuple(1 if c == 'm' else 0 for c in s)
d = pickle.load(open(sys.argv[1], 'rb'))
base = errset(d)
for p in [p for p in d.instantiate() if not p.sticky]:
    if not any("'no_carrier'" in e and f"'{p.name}'" in e for e in base): continue
    done = False
    for c0 in cand_cells(d, p):
        for m in 'SH':
            d2 = copy.deepcopy(d); d2.body('h_' + p.name, W(wrot(p.f)), m); d2.glue('h_' + p.name, c0)
            e = errset(d2)
            if not (e - base) and not any("'no_carrier'" in x and f"'{p.name}'" in x for x in e):
                d, base, done = d2, e, True; break
        if done: break
    k = 0
    while not done:
        miss = sorted({int(x.split(',')[1]) for x in base if "'no_carrier'" in x and f"'{p.name}'" in x})
        if not miss: break
        opts = tries(d, p.name, miss)
        news = [o for o in opts if o[0] == 'new']
        if not news: print(p.name, 'FAILED', miss); break
        o = news[0]; k += 1
        nm = f'g{k}_{p.name}'
        d.body(nm, W(o[1].split('_')[-1]), o[2]); d.glue(nm, o[3]); base = errset(d)
from collections import Counter
print(Counter(e[0] for e in d.check())); print('max', max(o+r+f for (o,r,f,_) in d.loads().values()), 'bodies', len(d.bodies))
pickle.dump(d, open(sys.argv[2], 'wb'))
