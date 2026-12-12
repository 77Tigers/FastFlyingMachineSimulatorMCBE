"""Which body sets (P = M0 plus mmwmmw / tower words) close with RIGID pistons only (closure.py rules, race rule on)?"""
import itertools, time
from closure import *
T = time.time()
pool = ['M1', 'M2'] + [f'T{w}' for w in range(6)]
for k in range(2, 8):
    for extra in itertools.combinations(pool, k):
        names = ('M0',) + extra
        Bs = {n: word(WORDS[n]) for n in names}
        o = options(Bs)
        ok = all(any([h for h in hs if h != 'hop'] for (_, _, hs, _) in v) for v in o.values())
        if ok: print('rigid-closable:', names)
    print('size', k + 1, 'done', round(time.time() - T, 1))
    if time.time() - T > 4: break
