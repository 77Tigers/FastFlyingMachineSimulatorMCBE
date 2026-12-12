"""route one body with connectivity while the others are fixed (from a previous answer).
python seq.py SPEC.json SOL.json BODY BUDGET [OUT]   (SOL cells of BODY are dropped; env R3BOX)"""
import sys, json, os, time
import r3
from spacetime_route import route
t0 = time.time()
spec = dict(r3.SPEC); spec.update(json.load(open(sys.argv[1])))
sol = json.load(open(sys.argv[2])); bb = sys.argv[3]
for b, cs in sol.items():
    if b in bb: continue
    for c in cs: spec['cells'] = spec['cells'] + [[b, 'G', c]]
d = r3.build(spec)
box = json.loads(os.environ.get('R3BOX', '[[-6,2],[-4,5],[-4,5]]'))
s = route(d, {b: box for b in bb}, budget=float(sys.argv[4]) - (time.time() - t0) - 0.3, tie=r3.tie, verbose=False,
          conn=True, minload=bool(os.environ.get('R3MINLOAD')), first=bool(os.environ.get('R3FIRST')))
print('route', None if s is None else {b: len(v) for b, v in s.items()}, '%.1fs' % (time.time() - t0))
if s:
    for b, cs in s.items():
        for c in cs: d.bodies[b].cells[c] = ('G',)
    e = d.check(); print(len(e), 'errors', e[:4]); d.report()
    out = {b: v for b, v in sol.items() if b not in bb}; out.update({b: [list(c) for c in cs] for b, cs in s.items()})
    json.dump(out, open(sys.argv[5] if len(sys.argv) > 5 else 'seq_out.json', 'w'))
