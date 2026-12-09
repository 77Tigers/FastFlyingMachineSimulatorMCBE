"""Can the PL19 ring power itself with one redstone block per body (12 cells, load 18)?  Remove all 12 RBs, then for
each body list the single RB cells (beside its own glue) that power some pistons exactly at their fire slots and add
no other error; then look for a cover of all 24 pistons with at most one RB per body.
usage: python rbshare.py [IN.pkl] [--obs]"""
import sys, pickle, copy, itertools, time
import v1add
from spacetime import nb, sx, DIRS
from v1 import HERE
t0 = time.time()
src = sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith('--') else str(HERE.parent / 'ptp' / 'pl19_six.pkl')
d = pickle.load(open(src, 'rb'))
for b in d.bodies.values():
    for c in [c for c, k in b.cells.items() if k[0] == 'R']: del b.cells[c]
base = {repr(e) for e in d.check()}
need = sorted({e[2] for e in d.check() if e[0] == 'power'})
print('need', len(need), 'other errors', len([e for e in d.check() if e[0] != 'power']))
occ0 = {c for b in d.bodies.values() for c in b.cells}
cover = {}
for n, b in d.bodies.items():
    g = [c for c, k in b.cells.items() if k[0] == 'G']
    cands = {q for c in g for q in nb(c)} - set(b.cells)
    opts = []
    for c in sorted(cands):
        kinds = [('R',)] + ([('O', k) for k in range(6)] if '--obs' in sys.argv else [])
        for kind in kinds:
            if kind[0] == 'R': d.rb(n, c)
            else: d.obs(n, c, kind[1])
            e = {repr(x) for x in d.check()}
            del b.cells[c]
            if any(x not in base for x in e): continue
            fixed = tuple(p for p in need if not any(f"'{p}'" in x and "'power'" in x for x in e))
            if fixed: opts.append((fixed, c, kind))
    opts.sort(key=lambda o: -len(o[0]))
    cover[n] = opts
    print(n, 'best', [(len(o[0]), o[0], o[1], o[2]) for o in opts[:4]])
# exact cover search: one option (or none) per body, union = need
names = list(cover)
best = [None]
def rec(i, got, pick):
    if set(need) <= got: best[0] = list(pick); return True
    if i == len(names): return False
    # bound: remaining bodies x max option size
    if len(set(need) - got) > sum(max((len(o[0]) for o in cover[m]), default=0) for m in names[i:]): return False
    for o in cover[names[i]]:
        if rec(i + 1, got | set(o[0]), pick + [(names[i], o)]): return True
    return rec(i + 1, got, pick)
ok = rec(0, set(), [])
print('cover with <= 1 per body:', ok, best[0], 'time %.1f' % (time.time() - t0))
