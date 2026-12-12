"""A six-tower screw: bodies T0..T5 (T_w = mmmmww rested at w, w+1), all six phases, driven only by each other
(slot plan of tools/slot_closure.py T0..T5 --assign, rider floor 4, every piston rigid on its host):
  T_v moves at v+2 (push fired v+2 on host T_{v+2}), v+3 (pull fired v+2, same host, same lane: push-then-pull),
  v+4 (pull fired v+3 on T_{v+3}), v+5 (pull fired v+4 on T_{v+4}).
Each victim v gets three lanes (side columns of its home column, contact cell at x 0): L2 (push + pull from T_v+2),
L3 and L4 (pulls).  Pusher at x0 + D[f] - 1, sticky at x0 + D[f+1] + 2 (the victim's contact at the end of slot f,
plus 2).  Hosts and power are added later (rb6t.py, route, joins).
usage: python gen6t.py LAYOUT  -> LAYOUT_0.pkl"""
import sys, pickle, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[5]
sys.path.insert(0, str(ROOT / 'tools'))
from spacetime import Design

def T(w): return tuple(0 if (t - w) % 6 in (0, 1) else 1 for t in range(6))
MAT = {0: 'S', 2: 'H', 4: 'H', 3: 'H', 5: 'S', 1: 'S'}   # rungs 0-3 2-5 4-1 differ; same-material pairs 2-4 and 1-5 (triangles cannot be 2-coloured)
LAYOUTS = {
    # 2x3 grid, spacing 3: top T0 T2 T4, bottom T3 T5 T1 (rungs 0-3, 2-5, 4-1 vertical); lanes = side columns
    'g3': dict(home={0: (0, 0), 2: (3, 0), 4: (6, 0), 3: (0, 3), 5: (3, 3), 1: (6, 3)}),
    'g2': dict(home={0: (0, 0), 2: (2, 0), 4: (4, 0), 3: (0, 2), 5: (2, 2), 1: (4, 2)}),
}

XSEP = 6
def lanes_for(home):
    """victim v -> {host h: (lane column, x0)}.  A lane column touches v's home column (and, when possible, h's);
    a column already used by a lane gets the next lane XSEP higher in x.  Columns next to another body of the same
    material are avoided."""
    out = {v: {} for v in home}; owner = {c: v for v, c in home.items()}; uses = {}
    adj = lambda a, b: abs(a[0] - b[0]) + abs(a[1] - b[1]) == 1
    for v, h in sorted(((v, (v + k) % 6) for v in home for k in (2, 3, 4)), key=lambda vh: (abs(home[vh[0]][0] - home[vh[1]][0]) + abs(home[vh[0]][1] - home[vh[1]][1]), vh)):
        hv = home[v]
        sides = [(hv[0] + a, hv[1] + b) for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1))]
        sides = [s for s in sides if s not in owner or owner[s] == 'lane']
        bad = lambda s: sum(1 for c, o in owner.items() if o not in ('lane', v, h) and adj(c, s))
        s = min(sides, key=lambda s: (abs(s[0] - home[h][0]) + abs(s[1] - home[h][1]), bad(s), uses.get(s, 0), s))
        owner[s] = 'lane'; out[v][h] = (s, XSEP * uses.get(s, 0)); uses[s] = uses.get(s, 0) + 1
    return out

def build(layout):
    home = LAYOUTS[layout]['home']; d = Design(); L = lanes_for(home)
    for w in range(6):
        B = d.body(f'T{w}', T(w), MAT[w]); B.cells[(0,) + home[w]] = ('G',)
    for v in range(6):
        B = d.bodies[f'T{v}']
        for h, (col, x0) in L[v].items():
            B.cells[(x0,) + col] = ('G',)
            for x in range(1, x0 + 1): B.cells[(x,) + home[v]] = ('G',)   # home column up to the lane's level
            f = h
            if h == (v + 2) % 6:
                d.piston(f'p{h}_{v}', False, f, (x0 + B.D[f] - 1,) + col, f'T{v}', note=f'host T{h}')
            d.piston(f's{h}_{v}', True, f, (x0 + B.D[(f + 1) % 6] + (4 if (f + 1) % 6 < f else 0) + 2,) + col, f'T{v}', note=f'host T{h}')
    return d, L

if __name__ == '__main__':
    lay = sys.argv[1]; d, L = build(lay)
    import collections
    e = d.check(); print('lanes', L); print(collections.Counter(x[0] for x in e)); print([x for x in e if x[0] not in ('no_carrier', 'power')][:10])
    pickle.dump(d, open(f'{lay}_0.pkl', 'wb'))
