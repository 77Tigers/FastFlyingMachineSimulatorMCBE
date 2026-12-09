"""Ring without its front RBs (nofrontrb.pkl, every body at 12 cells, load 18): which words w can power the ring's
stickies with one RB on a separate front body of word w?  For each w and candidate RB cell, the stickies it fixes
with no new error.  usage: python frontpow.py [IN.pkl]"""
import sys, pickle, itertools, time
import v1add
from spacetime import nb, sx
from collections import defaultdict
t0 = time.time()
d = pickle.load(open(sys.argv[1] if len(sys.argv) > 1 else 'nofrontrb.pkl', 'rb'))
base = {repr(e) for e in d.check()}
need = {e[2]: e[1] for e in d.check() if e[0] == 'power'}
P = {p.name: p for p in d.instantiate()}
words = sorted({w for w in itertools.product((0, 1), repeat=6) if sum(w) == 4})
res = defaultdict(list)
for w in words:
    D = [sum(w[:t]) for t in range(7)]
    cands = set()
    for s, f in need.items():
        pos = P[s].P[f]; front = sx(pos, P[s].face)
        for q in nb(pos):
            if q != front: cands.add(sx(q, -D[f]))
    for c in sorted(cands):
        d.body('F', w, 'H'); d.rb('F', c)
        e = {repr(x) for x in d.check()}
        del d.bodies['F']
        if e - base: continue
        fixed = sorted(n for n in need if not any(f"'{n}'" in x for x in e))
        if fixed: res[w].append((c, fixed))
ws = lambda w: ''.join('m' if x else 'w' for x in w)
for w in words:
    cov = sorted({n for c, fx in res[w] for n in fx})
    two = [(c, fx) for c, fx in res[w] if len(fx) > 1]
    print(ws(w), len(cov), cov, 'doubles', two[:4])
print('time %.1f' % (time.time() - t0))
