"""Front power bodies for the RB-less ring (nofrontrb.pkl): each body = RBs beside ring stickies at their fire slots
+ the shortest clean glue tree joining them (BFS, every added cell checker-clean).
usage: python frontbuild.py OUT.pkl  (bodies below)"""
import sys, pickle, copy, time
from collections import deque
import v1add
from spacetime import nb, sx
from drive import E
def W(s): return tuple(1 if c == 'm' else 0 for c in s)
FRONT = [  # name, word, material, RB cells (slot-0 frame of the body)
    ('F1', 'wmwmmm', 'H', [(4, 1, 1), (4, 4, 1), (4, -1, -1), (4, 6, 3)]),
    ('F2', 'mmmwmw', 'H', [(3, 0, 2), (3, 5, 0), (4, 1, 0), (4, 4, 2)]),
    ('F3', 'mwmwmm', 'H', [(4, 3, 2), (4, 2, 0)]),
    ('F4', 'wmmmwm', 'H', [(4, 2, 3), (4, 3, -1)]),
]
def bfs_join(d, F, comp, goal, base, maxlen=12, xmin=3):
    """shortest clean glue path from a neighbour of comp to a cell in goal (path includes the goal cell)."""
    b = d.bodies[F]; seen = set(b.cells); q = deque()
    for c in comp:
        for n in nb(c):
            if n not in seen and n[0] >= xmin: seen.add(n); q.append([n])
    while q:
        p = q.popleft()
        d2 = copy.deepcopy(d)
        for c in p: d2.glue(F, c)
        if set(E(d2)) - base: continue
        if p[-1] in goal: return p, d2
        if len(p) >= maxlen: continue
        for n in nb(p[-1]):
            if n not in seen and n[0] >= xmin: seen.add(n); q.append(p + [n])
    return None, None
if __name__ == '__main__':
    t0 = time.time()
    d = pickle.load(open('nofrontrb.pkl', 'rb'))
    only = sys.argv[2:]  # optional subset of front bodies
    for name, w, m, rbs in FRONT:
        if only and name not in only: continue
        d.body(name, W(w), m)
        for r in rbs: d.rb(name, r)
        base = set(E(d))
        # first RB: a glue neighbour
        comp = None
        for n in nb(rbs[0]):
            if n in d.bodies[name].cells: continue
            d2 = copy.deepcopy(d); d2.glue(name, n)
            if not (set(E(d2)) - base): comp = [n]; d = d2; break
        if comp is None: print(name, 'no glue for', rbs[0]); continue
        base = set(E(d))
        for r in rbs[1:]:
            goal = {n for n in nb(r) if n not in d.bodies[name].cells}
            p, d2 = bfs_join(d, name, [c for c, k in d.bodies[name].cells.items() if k[0] == 'G'], goal, base)
            if p is None: print(name, 'cannot reach', r); break
            d = d2; base = set(E(d))
        print(name, 'cells', len(d.bodies[name].cells), 'time %.1f' % (time.time() - t0))
    from collections import Counter
    e = d.check(); print(Counter(x[0] for x in e))
    for x in e: print(x)
    d.report()
    pickle.dump(d, open(sys.argv[1], 'wb'))
