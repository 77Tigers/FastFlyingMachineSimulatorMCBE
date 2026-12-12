"""greedy connector: join each body's glue components by shortest checker-clean paths (cells added with their
rot180 images).  python greedy.py SPEC.json SOL.json [ORDER] [OUT]   env R3BOX, budget 4.5 s"""
import sys, json, os, time
from collections import deque
import r3
from spacetime import nb
T0 = time.time(); BUD = float(os.environ.get('GBUD', '4.5'))
spec = dict(r3.SPEC); spec.update(json.load(open(sys.argv[1])))
sol = json.load(open(sys.argv[2]))
order = sys.argv[3] if len(sys.argv) > 3 else 'ABC'
for b, cs in sol.items():
    for c in cs: spec['cells'] = spec['cells'] + [[b, 'G', c]]
d = r3.build(spec)
box = json.loads(os.environ.get('R3BOX', '[[-6,3],[-4,5],[-4,5]]'))
inbox = lambda p: all(box[i][0] <= p[i] <= box[i][1] for i in range(3))
hardkeys = lambda e: {repr(x) for x in e if x[0] != 'no_carrier'}
def comps(b):
    cells = d.bodies[b].cells; G = [p for p, k in cells.items() if k[0] == 'G']
    par = {p: p for p in G}
    def f(p):
        while par[p] != p: par[p] = par[par[p]]; p = par[p]
        return p
    for p in G:
        for q in nb(p):
            if q in par: par[f(p)] = f(q)
    cs = {}
    for p in G: cs.setdefault(f(p), set()).add(p)
    # sources attach to a neighbouring glue cell; an isolated source is its own component
    for p, k in cells.items():
        if k[0] != 'G' and not any(q in par for q in nb(p)): cs[p] = {p}
    return sorted(cs.values(), key=len, reverse=True)
def occupied(p): return any(p in bd.cells for bd in d.bodies.values())
def ok_add(b, cells, base):
    for c in cells:
        for q in (c, r3.R(c)): d.bodies[b].cells[q] = ('G',)
    e = d.check(); good = not (hardkeys(e) - base)
    if not good:
        for c in cells:
            for q in (c, r3.R(c)): d.bodies[b].cells.pop(q, None)
    return good, e
base = hardkeys(d.check())
for b in order:
    banned = set()
    while time.time() - T0 < BUD:
        cs = comps(b)
        if len(cs) == 1: print(b, 'connected', len(d.bodies[b].cells), 'cells'); break
        main = cs[0]; others = set().union(*cs[1:])
        # BFS from main through empty legal cells to a cell adjacent to another component
        prev = {p: None for p in main}; dq = deque(main); hit = None
        while dq and hit is None:
            p = dq.popleft()
            for q in nb(p):
                if q in prev: continue
                if q in others: hit = p; break
                if occupied(q) or q in banned or not inbox(q): continue
                prev[q] = p; dq.append(q)
        if hit is None: print(b, 'no path;', len(cs), 'components', [sorted(c)[:2] for c in cs]); break
        path = []
        p = hit
        while prev[p] is not None: path.append(p); p = prev[p]
        good, e = ok_add(b, path, base)
        if good: print("  ", b, "path", len(path), "comps", len(cs)); continue
        for c in path:                       # ban the first cell that is bad on its own
            g1, _ = ok_add(b, [c], base)
            if g1:
                for q in (c, r3.R(c)): d.bodies[b].cells.pop(q, None)
            else: banned.add(c); break
        else: banned.add(path[0])
    else: print(b, 'time')
e = d.check(); print(len(e), 'errors', [x for x in e if x[0] != 'no_carrier'][:4], 'no_carrier', sum(x[0] == 'no_carrier' for x in e))
d.report(); print('%.1fs' % (time.time() - T0))
out = {b: [list(p) for p, k in d.bodies[b].cells.items() if k[0] == 'G'] for b in 'ABC'}
json.dump(out, open(sys.argv[4] if len(sys.argv) > 4 else 'greedy_out.json', 'w'))
