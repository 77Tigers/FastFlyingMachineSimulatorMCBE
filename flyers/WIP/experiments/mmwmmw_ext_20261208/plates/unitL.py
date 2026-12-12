"""Unit L: two SAME-class mmwmmw plates X, Y (rests 0, 3) that pull each other - a real two-body mmwmmw loop.
Moves of X (and Y): 1 = hopper pull by the other plate (sticky hY0 rides Y, fires 0), 2 = tower pull (T1 sticky,
fires 1), 4 = hopper pull (hY3, fires 3), 5 = tower pull (T4 sticky, fires 4).  Hoppers fire at the plates' rest
slots, so the plate that carries a hopper is its last carrier; at slot r+3 (plates resting) a tower carries it.
Powers: tower stickies by plate RBs (offset unique at the fire slot), f0 hoppers by a T4 RB, f3 hoppers by a T1 RB.
Positions are given in the slot-4 world frame (P4) unless noted; build() converts.
2-fold symmetric by construction: img(p at slot t) = R(p) + 2x at slot t+3 (frames of cycle 0: -4x when t+3 >= 6)."""
import sys, json, os
from geo import *
R = lambda p: (p[0], -p[1], -p[2])
DX = {'X': [0, 0, 1, 2, 2, 3, 4], 'T4': [0, 1, 2, 3, 4, 4, 4], 'T1': [0, 1, 1, 1, 2, 3, 4]}
DX['Y'] = DX['X']

def build(spec):
    d = Design()
    bodies = {'X': (mmwmmw(0), 'S'), 'Y': (mmwmmw(0), 'H'), 'T4': (tower(4), os.environ.get('ULT', 'S')), 'T1': (tower(1), os.environ.get('ULT', 'S'))}
    Bs = {k: B(d, k, w, m) for k, (w, m) in bodies.items()}
    img_body = {'X': 'Y', 'Y': 'X', 'T4': 'T1', 'T1': 'T4'}
    def put(b, s, cells, kind):
        for c in cells: Bs[b].at(s, tuple(c), kind=kind)
    def img(p, s):   # state(t + 3) = R(state(t)) + 2 x; frames of cycle 0 (one cycle = +4)
        return (add(R(p), (-2, 0, 0)), s - 3) if s >= 3 else (add(R(p), (2, 0, 0)), s + 3)
    for b, s, kind, cells in spec['cells']:
        put(b, s, cells, kind)
        ib = img_body[b]
        for c in cells:
            q, s2 = img(tuple(c), s); put(ib, s2, [q], kind)
    for name, st, f, pos, victim in spec['pistons']:
        d.piston(name, st, f, tuple(pos), victim)
        q, f2 = img(tuple(pos), f)
        iname = name.translate(str.maketrans('XY14', 'YX41')) + "'"
        d.piston(iname, st, f2, q, img_body[victim])
    return d

SPEC = {
    # (body, slot frame, kind, cells) - images are added automatically (Y = R(X) at slot 4, T1 = image of T4)
    'cells': [
        ('T4', 4, 'G', [(0, 0, 2), (-1, 0, 2)]),
        ('T4', 4, 'R', [(1, 0, 2)]),
        ('X', 4, 'G', [(-3, 1, -3), (-3, 1, -2), (-3, 1, -1), (-3, 1, 0), (-3, 1, 1), (-3, 1, 2), (-3, 1, 3),
                       (-2, 1, 3), (-1, 1, 3), (-2, 1, -1), (-1, 1, -1), (-3, 0, 1), (-3, 0, -3)]),
        ('X', 4, 'R', [(0, 1, 3), (0, 1, -1)]),
    ],
    # (name, sticky, fire slot, position at the start of the fire slot (world), victim)
    'pistons': [
        ('sX4', True, 4, (0, 1, 2), 'X'),
        ('sY4', True, 4, (0, -1, 2), 'Y'),
        ('hX0', True, 0, (-3, 0, 3), 'Y'),
        ('hY0', True, 0, (-3, 0, 1), 'X'),
    ],
}

if __name__ == '__main__':
    spec = json.load(open(sys.argv[1])) if len(sys.argv) > 1 else SPEC
    d = build(spec)
    e = d.check()
    for x in e: print(x)
    print(len(e), 'errors')
    d.report()
