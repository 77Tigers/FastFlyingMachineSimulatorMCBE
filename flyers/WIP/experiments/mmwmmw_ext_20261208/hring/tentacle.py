"""Grow a tentacle (shortest clean glue path) from BODY to the plane x <= XT, so its drive pistons get room.
usage: python tentacle.py IN.pkl BODY OUT.pkl [--xt -6] [--maxlen 8] [--skip N]  (skip: take the N-th tentacle found)"""
import sys, pickle, copy
from collections import deque
from drive import E, glue0
from spacetime import nb
def tentacles(d, H, xt=-6, maxlen=8):
    base = set(E(d)); b = d.bodies[H]
    q = deque(([c], ) for c in ())  # placeholder
    q = deque(); seen = set(b.cells)
    for c in sorted(glue0(b)):
        for n in nb(c):
            if n not in seen: q.append([n]); seen.add(n)
    while q:
        p = q.popleft()
        d2 = copy.deepcopy(d)
        for c in p: d2.glue(H, c)
        if set(E(d2)) - base: continue
        if p[-1][0] <= xt: yield p, d2; continue
        if len(p) >= maxlen: continue
        for n in nb(p[-1]):
            if n in seen: continue
            seen.add(n); q.append(p + [n])
if __name__ == '__main__':
    a = sys.argv
    xt = int(a[a.index('--xt') + 1]) if '--xt' in a else -6
    ml = int(a[a.index('--maxlen') + 1]) if '--maxlen' in a else 8
    sk = int(a[a.index('--skip') + 1]) if '--skip' in a else 0
    d = pickle.load(open(a[1], 'rb'))
    for i, (p, d2) in enumerate(tentacles(d, a[2], xt, ml)):
        if i < sk: continue
        print('tentacle', len(p), p); pickle.dump(d2, open(a[3], 'wb')); break
    else: print('none')
