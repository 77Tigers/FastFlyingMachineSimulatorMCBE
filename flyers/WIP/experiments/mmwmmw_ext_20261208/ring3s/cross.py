"""Cross core: one victim V (class v) whose four lanes surround one spine column N = (0, 0):
P pusher lane (1,0) contact x0, P sticky lane (0,1) pulled cell x0-4 (same fire x as the pusher),
Q pusher lane (-1,0) contact xq, Q sticky lane (0,-1) pulled xq-4.  Spine = glue (x, 0, 0), x in SPINE.
Prints the victim's own errors (no carriers / power / foreign bodies yet).
python cross.py v x0 xq spine_lo spine_hi"""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[5] / 'tools'))
from spacetime import Design
def word(c): return tuple(0 if t % 3 == c % 3 else 1 for t in range(6))
def victim(v, x0, xq, lo, hi, d=None, name='V', mat='S', off=(0, 0, 0), lanes=((1, 0), (0, 1), (-1, 0), (0, -1)), ps=-4, rbs=()):
    d = d or Design()
    d.body(name, word(v), mat); b = d.bodies[name]
    o = lambda x, y, z: (x + off[0], y + off[1], z + off[2])
    for x in range(lo, hi + 1): d.glue(name, o(x, 0, 0))
    (py, pz), (sy, sz), (qy, qz), (ty, tz) = lanes
    d.glue(name, o(x0, py, pz), o(x0 + ps, sy, sz), o(xq, qy, qz), o(xq + ps, ty, tz))
    for r in rbs: d.rb(name, o(*r))
    f1, f2 = (v + 1) % 6, (v + 4) % 6
    D = b.D
    d.piston(name + 'Pa', False, f1, o(x0 + D[f1] - 1, py, pz), name)
    d.piston(name + 'Pb', True, f1, o(x0 + ps + D[f1] + 3, sy, sz), name)
    d.piston(name + 'Qa', False, f2, o(xq + D[f2] - 1, qy, qz), name)
    d.piston(name + 'Qb', True, f2, o(xq + ps + D[f2] + 3, ty, tz), name)
    return d
if __name__ == '__main__':
    v, x0, xq, lo, hi, ps = map(int, sys.argv[1:7])
    rbs = [tuple(map(int, a.split(','))) for a in sys.argv[7:]]
    d = victim(v, x0, xq, lo, hi, ps=ps, rbs=rbs)
    e = d.check()
    print([x for x in e if x[0] not in ('no_carrier', 'power')])
    print('power', [x[1:4] for x in e if x[0] == 'power'])
    d.report()
