"""Front engine on a checkerboard: lanes (piston columns along x) on black sites (y+z even), bodies' carrier columns
on white sites, labelled so that every black site has all four bodies A-D as neighbours:
  white (y odd, z even): A/B by ((y-1)/2 + z/2) mod 2;  white (y even, z odd): C/D by (y/2 + (z-1)/2) mod 2.
Pistons: the fplan.py choice (max riders 6).  Contacts at x = XOFF[lane] in the victim's slot-0 frame.
usage: python feng2.py LAYOUT OUT.pkl"""
import sys, pathlib, pickle
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[4] / 'tools'))
from spacetime import Design, sx
W = lambda s: tuple(1 if c == 'm' else 0 for c in s)
WORDS = dict(A='wmwmmm', B='mmmwmw', C='mwmwmm', D='wmmmwm')
MAT = dict(A='S', B='H', C='S', D='H')
PIST = [('A', 1, 'pull', 'A1'), ('A', 3, 'push', 'A34'), ('A', 4, 'pull', 'A34'), ('A', 5, 'pull', 'A5'),
        ('B', 0, 'push', 'B01'), ('B', 1, 'pull', 'B01'), ('B', 2, 'pull', 'B2'), ('B', 4, 'pull', 'B4'),
        ('C', 0, 'pull', 'C0'), ('C', 2, 'push', 'C2'), ('C', 4, 'pull', 'C4'), ('C', 5, 'pull', 'C5'),
        ('D', 1, 'pull', 'D1'), ('D', 2, 'pull', 'D2'), ('D', 3, 'pull', 'D3'), ('D', 5, 'push', 'D5')]
LANES = ['A1', 'A34', 'A5', 'B01', 'B2', 'B4', 'C0', 'C2', 'C4', 'C5', 'D1', 'D2', 'D3', 'D5']
def label(y, z):
    if (y + z) % 2 == 0: return None
    if y % 2: return 'AB'[((y - 1) // 2 + z // 2) % 2]
    return 'CD'[(y // 2 + (z - 1) // 2) % 2]
# black sites in a diamond-ish block, 14 of them
SITES = [(y, z) for y in range(0, 8) for z in range(0, 8) if (y + z) % 2 == 0]
LAYOUTS = {
    'rows': {l: s for l, s in zip(LANES, [(2, 2), (2, 4), (4, 2), (4, 4), (3, 3), (1, 3), (3, 1), (3, 5), (5, 3),
                                          (1, 1), (5, 5), (1, 5), (5, 1), (2, 6)])},
}
def build(layout, xoff=None):
    L = LAYOUTS[layout]; d = Design()
    for b, w in WORDS.items(): d.body(b, W(w), MAT[b])
    for lane, (y, z) in L.items():
        d.glue(lane[0], ((xoff or {}).get(lane, 0), y, z))
    for b, t, kind, lane in PIST:
        y, z = L[lane]; c = ((xoff or {}).get(lane, 0), y, z); B = d.bodies[b]
        if kind == 'push': d.piston(f'{b}{t}p', False, t, sx(B.pos(c, t), -1), b)
        else: d.piston(f'{b}{t}s', True, (t - 1) % 6, sx(B.pos(c, t or 6), 2), b)
    return d
def lattice_ok(b, c):
    """body b may use white sites of its own label, and black sites (connections)."""
    lb = label(c[1], c[2]); return lb is None or lb == b
if __name__ == '__main__':
    from collections import Counter
    d = build(sys.argv[1])
    e = d.check(); print(Counter(x[0] for x in e))
    for x in e:
        if x[0] not in ('no_carrier', 'power'): print(x)
    pickle.dump(d, open(sys.argv[2], 'wb'))
