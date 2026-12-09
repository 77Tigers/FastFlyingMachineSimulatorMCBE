"""Route the missing carrier pads (+ joins) of a ring6.py chain.  python ring6route.py CHAIN.json [nocon|route] budget
env RB = box margin around each body's cells (default 1), RMINLOAD, RFIRST, RMAXADD, RV, ROUT"""
import sys, os, json, time
import ring6
from spacetime import nb, sx
from spacetime_route import route, _key, _box
t0 = time.time()
c = json.load(open(sys.argv[1])); mode = sys.argv[2] if len(sys.argv) > 2 else 'nocon'
d = ring6.design(c['o'], [tuple(x) for x in c['p']], tuple(c['shift']))
NAMES = ['X%d' % i for i in range(6)]
def tie(b, p): return (NAMES[(NAMES.index(b) + 3) % 6], ring6.R(p))
base = d.check(); bk = {_key(x) for x in base}
hard = [x for x in base if x[0] != 'no_carrier']
print('base', len(base), 'hard', hard[:4])
need = {(x[2], x[1]) for x in base if x[0] == 'no_carrier'}
cells = set()
for p in d.pistons:
    for t in range(6):
        if p.frozen(t): continue
        for b, B in d.bodies.items():
            if not B.word[t]: continue
            for q in nb(p.P[t]) + [sx(p.P[t], -1)]: cells.add((b, sx(q, -B.D[t])))
if mode == 'route':
    m = int(os.environ.get('RB', '1'))
    for b, B in d.bodies.items():
        cs = list(B.cells)
        for i in range(3): pass
        bx = tuple((min(q[i] for q in cs) - m, max(q[i] for q in cs) + m) for i in range(3))
        for q in _box(bx): cells.add((b, q))
cand = {}
for (b, q) in cells:
    if q in d.bodies[b].cells: continue
    b2, q2 = tie(b, q)
    if q2 in d.bodies[b2].cells: continue
    d.bodies[b].cells[q] = ('G',); d.bodies[b2].cells[q2] = ('G',)
    e = d.check()
    del d.bodies[b].cells[q]; del d.bodies[b2].cells[q2]
    if any(_key(x) not in bk for x in e): continue
    cand[(b, q)] = need - {(x[2], x[1]) for x in e if x[0] == 'no_carrier'}
    if time.time() - t0 > 3.0: print('candidate time cap'); break
print('candidates', len(cand), '%.1fs' % (time.time() - t0))
sol = route(d, {}, cand=cand, budget=float(sys.argv[3]) - (time.time() - t0) - 0.3, tie=tie, verbose=bool(os.environ.get('RV')),
            conn=mode == 'route', minload=bool(os.environ.get('RMINLOAD')), first=bool(os.environ.get('RFIRST')),
            maxadd=int(os.environ['RMAXADD']) if os.environ.get('RMAXADD') else None)
print('route', None if sol is None else {b: len(v) for b, v in sol.items()}, '%.1fs' % (time.time() - t0))
if sol:
    for b, cs in sol.items():
        for q in cs: d.bodies[b].cells[q] = ('G',)
    e = d.check(); print(len(e), 'errors', e[:6]); d.report()
    json.dump({b: [list(q) for q in cs] for b, cs in sol.items()}, open(os.environ.get('ROUT', 'ring6_sol.json'), 'w'))
