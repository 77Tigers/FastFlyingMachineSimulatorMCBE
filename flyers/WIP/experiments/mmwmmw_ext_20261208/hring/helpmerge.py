"""Join the prescribed helper pieces of a design into fewer bodies: pieces of the same word and material are joined by
the shortest checker-clean glue path (frontbuild.bfs_join), each join together with its 2-fold image (sym.py map) when
the image group exists.  Ring bodies (X*) are never touched.
usage: python helpmerge.py IN.pkl OUT.pkl [--maxlen 6] [--budget 4.5] [--only WORD]"""
import sys, pickle, copy, time, re
from collections import defaultdict
import v1add
from spacetime import nb
from drive import E
from frontbuild import bfs_join
t0 = time.time()
a = sys.argv
ML = int(a[a.index('--maxlen') + 1]) if '--maxlen' in a else 6
BUDGET = float(a[a.index('--budget') + 1]) if '--budget' in a else 4.5
ONLY = a[a.index('--only') + 1] if '--only' in a else None
d = pickle.load(open(a[1], 'rb'))
def img(c): return (c[0], 5 - c[1], 2 - c[2])
ws = lambda w: ''.join('m' if x else 'w' for x in w)

def groups(d):
    g = defaultdict(list)
    for n, b in d.bodies.items():
        if not n.startswith('X'): g[(ws(b.word), b.mat)].append(n)
    return g

def merge(d, keep, other):
    d2 = copy.deepcopy(d)
    for c, k in d2.bodies[other].cells.items(): d2.bodies[keep].cells[c] = k
    del d2.bodies[other]
    return d2

def join(d, keep, other):
    """keep + other joined by a clean glue path, or None."""
    base = set(E(d))
    d2 = merge(d, keep, other)
    comp = [c for c, k in d.bodies[keep].cells.items() if k[0] == 'G'] or list(d.bodies[keep].cells)
    goal_cells = [c for c, k in d.bodies[other].cells.items() if k[0] == 'G'] or list(d.bodies[other].cells)
    goal = {n for g in goal_cells for n in nb(g)} - set(d2.bodies[keep].cells)
    if any(n in d.bodies[keep].cells for g in goal_cells for n in nb(g)):   # already touching
        return d2 if not (set(E(d2)) - base) else None
    p, d3 = bfs_join(d2, keep, comp, goal, set(E(d2)), maxlen=ML, xmin=-99)
    if p is None: return None
    if set(E(d3)) - base: return None
    return d3

done = set()
g = groups(d)
for (w, m), names in sorted(g.items()):
    if ONLY and w != ONLY: continue
    if (w, m) in done: continue
    names = sorted(names, key=lambda n: -len(d.bodies[n].cells))
    keep = names[0]
    for other in names[1:]:
        if time.time() - t0 > BUDGET: print('budget'); break
        if other not in d.bodies or keep not in d.bodies: continue
        d2 = join(d, keep, other)
        print(w, m, keep, '+', other, 'ok' if d2 else 'no', 'cells', len(d2.bodies[keep].cells) if d2 else '-',
              '%.1f s' % (time.time() - t0), flush=True)
        if d2: d = d2
    done.add((w, m))
from collections import Counter
print(Counter(x[0] for x in d.check()), 'bodies', sum(1 for n in d.bodies if not n.startswith('X')),
      'time %.1f' % (time.time() - t0))
import drive; print('max load', drive.maxload(d))
pickle.dump(d, open(a[2], 'wb'))
