"""Two-body 3 bps flyer (2026-12-15): A and B carry and fire all six pistons; nothing else moves.
Words in 2 rt slots (5 per cycle, +3 per cycle), from timing.py: A mmmww (slime), B wmwmm (honey).
A: pushed at 0 and 2, pulled at 1.  B: pulled at 1 and 4, pushed at 3.
    python build.py [out.flyer [limit]]
"""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[4] / 'tools'))
from spacetime import Design, Piston

WORDS = {'A': ((1, 1, 1, 0, 0), 'S'), 'B': ((0, 1, 0, 1, 1), 'H')}
# name, victim, slot it moves the victim, push?, lane (y, z), power (body, kind, side) - side: lane offset of the source
PISTONS = [
    ('qA1', 'A', 1, False, (0, 0), ('A', 'rb', (1, 0))),
    ('qB1', 'B', 1, False, (2, 0), ('A', 'rb', (-1, 0))),
    ('pA0', 'A', 0, True, (1, 1), ('A', 'rb', (0, -1))),
    ('pB3', 'B', 3, True, (4, 0), ('B', 'rb', (1, 0))),
    ('qB4', 'B', 4, False, (6, 0), ('B', 'rb', (-1, 0))),
    ('pA2', 'A', 2, True, (8, 0), ('B', 'obs', (1, 0))),
]
RB_FRONT = {'pA2'}   # pushes a redstone block into its victim's glue: glue in front would drag pA2's observer
DIR = {(1, 0): 3, (-1, 0): 2, (0, 1): 5, (0, -1): 4}     # observer facing back toward the lane


def design():
    d = Design(cycle_dx=3, slots=5); d.T = 5
    for n, (w, m) in WORDS.items(): d.body(n, w, m)
    for name, v, s, push, (y, z), (pb, kind, (dy, dz)) in PISTONS:
        f = s % 5 if push else (s - 1) % 5
        p = d.piston(name, not push, f, (0, y, z), v)
        V = d.bodies[v]
        if push and name in RB_FRONT:
            d.rb(v, (1 - V.D[f], y, z)); d.glue(v, (2 - V.D[f], y, z))     # the block pushes the glue in front
        elif push: d.glue(v, (1 - V.D[f], y, z))
        else: d.glue(v, (p.P[f + 1][0] - 2 - V.D[f + 1], y, z))
        x = -d.bodies[pb].D[f]                  # the piston's x in pb's frame at the start of f
        cell = (x, y + dy, z + dz)
        if kind == 'rb': d.rb(pb, cell)
        else: d.obs(pb, cell, DIR[(dy, dz)])
    return d


def carriers(box=((-6, 3), (-1, 10), (-1, 2))):
    """the fewest glue cells that carry every piston (bodies not yet connected: tools/spacetime_join.py does that)"""
    from spacetime_route import route
    d = design(); route(d, {'A': box, 'B': box}, budget=4, conn=False, verbose=False)
    return d


if __name__ == '__main__':
    # python build.py carry  -> carry.pkl;  then tools/spacetime_join.py free/join -> joined.pkl;  python build.py OUT LIMIT
    import pickle
    if sys.argv[1:] == ['carry']:
        d = carriers(); pickle.dump(d, open('carry.pkl', 'wb'))
    else:
        d = pickle.load(open('joined.pkl', 'rb')) if pathlib.Path('joined.pkl').exists() else design()
    errs = d.check()
    for e in errs: print(*e)
    print(len(errs), 'errors'); d.report()
    if len(sys.argv) > 1 and sys.argv[1] != 'carry':
        d.to_flyer(0, limit=int(sys.argv[2]) if len(sys.argv) > 2 else 60).save(sys.argv[1])
