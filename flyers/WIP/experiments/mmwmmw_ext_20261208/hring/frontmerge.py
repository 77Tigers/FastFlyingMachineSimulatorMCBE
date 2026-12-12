"""Merge same-word front power bodies of fs1.pkl into one body per word (BFS glue paths, checker-clean).
usage: python frontmerge.py IN.pkl OUT.pkl [--mat H|S|keep] [--maxlen 12]"""
import sys, pickle, copy, time
from collections import defaultdict
import v1add
from drive import E
from frontbuild import bfs_join
t0 = time.time()
a = sys.argv
d = pickle.load(open(a[1], 'rb'))
ml = int(a[a.index('--maxlen') + 1]) if '--maxlen' in a else 12
groups = defaultdict(list)
for n, b in d.bodies.items():
    if n.startswith('F_'): groups[b.word].append(n)
ws = lambda w: ''.join('m' if x else 'w' for x in w)
for w, names in groups.items():
    keep = names[0]
    for other in names[1:]:
        # move other's cells into keep (same material as keep), then join with a glue path
        d2 = copy.deepcopy(d)
        for c, k in d2.bodies[other].cells.items(): d2.bodies[keep].cells[c] = k
        del d2.bodies[other]
        base = set(E(d))  # errors before (other still separate)
        cells_k = [c for c, k in d.bodies[keep].cells.items() if k[0] == 'G']
        goal = {c for c, k in d.bodies[other].cells.items() if k[0] == 'G'}
        from spacetime import nb
        goalnb = {n for g in goal for n in nb(g)} - set(d2.bodies[keep].cells)
        # errors of the merged design without the path, minus the ones a path can fix, must not be new
        p, d3 = bfs_join(d2, keep, cells_k, goalnb, set(E(d2)), maxlen=ml, xmin=2)
        if p is None: print(ws(w), keep, '+', other, 'no path'); continue
        new = set(E(d3)) - base
        if new: print(ws(w), keep, '+', other, 'path', len(p), 'but', len(new), 'new errors', sorted(new)[:2]); continue
        d = d3; print(ws(w), keep, '+', other, 'path', len(p), 'cells', len(d.bodies[keep].cells))
from collections import Counter
e = d.check(); print(Counter(x[0] for x in e), 'time %.1f' % (time.time() - t0))
d.report()
pickle.dump(d, open(a[2], 'wb'))
