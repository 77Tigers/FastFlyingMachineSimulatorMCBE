"""Closed mmwmmw ring of 'cross' plates (cross.py core: spine (x0..x0+2) on the centre column, four contacts at x0
on the four lanes around it, RBs at x0-1 / x0+3 on the centre column; push-then-pull, the sticky pulls the cell
beside the pushed contact).  Each body is checker-clean alone (9 cells, own rider 1); the router adds carrier pads.
python r4.py SPEC.json [nocon|route] [budget]   env R4BOX (margin around the cores), R4FIRST, R4MINLOAD, R4MAXADD
SPEC: {"bodies": [[name, class, mat, [cy, cz], x0], ...], "tie": null | {"map": {name: name}, "R": [[a,b],[c,d]],
       "c": [cy, cz], "dt": 3}}"""
import sys, os, json, time, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[5] / 'tools'))
from spacetime import Design
from spacetime_route import route
from cross import victim
def build(spec):
    d = Design()
    for name, v, mat, (cy, cz), x0 in spec['bodies']:
        victim(v, x0, x0, x0, x0 + 2, d=d, name=name, mat=mat, off=(0, cy, cz), ps=0,
               rbs=[(x0 - 1, 0, 0), (x0 + 3, 0, 0)])
    return d
def boxes(spec, m):
    out = {}
    for name, v, mat, (cy, cz), x0 in spec['bodies']:
        out[name] = ((x0 - 1 - m[0], x0 + 3 + m[0]), (cy - m[1], cy + m[1]), (cz - m[1], cz + m[1]))
    return out
if __name__ == '__main__':
    t0 = time.time()
    spec = json.load(open(sys.argv[1])); d = build(spec)
    e = d.check(); hard = [x for x in e if x[0] != 'no_carrier']
    print(len(e), 'errors;', len(hard), 'hard', hard[:10])
    if len(sys.argv) > 2 and not hard:
        m = json.loads(os.environ.get('R4BOX', '[2, 2]'))
        bx = json.loads(os.environ['R4BOXES']) if os.environ.get('R4BOXES') else boxes(spec, m)
        sol = route(d, bx, budget=float(sys.argv[3]) - (time.time() - t0) - 0.3, verbose=bool(os.environ.get('R4V')),
                    conn=sys.argv[2] == 'route', minload=bool(os.environ.get('R4MINLOAD')), first=bool(os.environ.get('R4FIRST')),
                    maxadd=int(os.environ['R4MAXADD']) if os.environ.get('R4MAXADD') else None)
        print('route', None if sol is None else {b: len(v) for b, v in sol.items()}, '%.1fs' % (time.time() - t0))
        if sol:
            for b, cs in sol.items():
                for c in cs: d.bodies[b].cells[c] = ('G',)
            e = d.check(); print(len(e), 'errors', e[:6]); d.report()
            json.dump({b: [list(c) for c in cs] for b, cs in sol.items()}, open(os.environ.get('R4OUT', 'r4_sol.json'), 'w'))
