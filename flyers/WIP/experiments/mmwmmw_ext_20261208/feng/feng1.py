"""Front engine, first try: four wmwmmm-class bodies A=wmwmmm B=mmmwmw C=mwmwmm D=wmmmwm closing alone
(slot level: tools/slot_closure.py A=wmwmmm B=mmmwmw C=mwmwmm D=wmmmwm --assign, rider floor 5).
Pistons from that assignment; push-then-pull pairs (A3/A4, B0/B1) share a lane and a contact.  Each lane is a
(y, z) column; contacts at x = 0 in the body's slot-0 frame; the router (tools/spacetime_route.py) adds glue for
connectivity and carriers, then drive.fix_power adds power.  usage: python feng1.py LAYOUT [budget]"""
import sys, pathlib, pickle, time
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[4] / 'tools')); sys.path.insert(0, str(HERE.parent / 'hring'))
from spacetime import Design, sx
W = lambda s: tuple(1 if c == 'm' else 0 for c in s)
WORDS = dict(A='wmwmmm', B='mmmwmw', C='mwmwmm', D='wmmmwm')
MAT = dict(A='S', B='H', C='H', D='S')
# (body, move slot t, kind) kind: 'push' fired t, 'pull' fired t-1; lane key groups pistons sharing a contact
PIST = [('A', 1, 'pull', 'A1'), ('A', 3, 'push', 'A34'), ('A', 4, 'pull', 'A34'), ('A', 5, 'pull', 'A5'),
        ('B', 0, 'push', 'B01'), ('B', 1, 'pull', 'B01'), ('B', 2, 'pull', 'B2'), ('B', 4, 'pull', 'B4'),
        ('C', 0, 'pull', 'C0'), ('C', 2, 'push', 'C2'), ('C', 4, 'pull', 'C4'), ('C', 5, 'pull', 'C5'),
        ('D', 1, 'pull', 'D1'), ('D', 2, 'pull', 'D2'), ('D', 3, 'pull', 'D3'), ('D', 5, 'push', 'D5')]
LAYOUTS = {
    'quad2': None, 'mix2': None,
    # lane -> (y, z): bodies in 2x2 blocks of a 4x4 grid
    'quad': dict(A1=(0, 0), A34=(1, 0), A5=(0, 1), B01=(2, 0), B2=(3, 0), B4=(3, 1),
                 C0=(0, 2), C2=(0, 3), C4=(1, 3), C5=(1, 2), D1=(2, 2), D2=(3, 2), D3=(3, 3), D5=(2, 3)),
    # interleaved: neighbours belong to different bodies (more carrier contacts)
    'mix': dict(A1=(0, 0), B01=(1, 0), C0=(2, 0), D1=(3, 0), A34=(1, 1), B2=(2, 1), C2=(3, 1), D2=(0, 1),
                A5=(2, 2), B4=(3, 2), C4=(0, 2), D3=(1, 2), C5=(3, 3), D5=(0, 3)),
}
for k in ('quad', 'mix'):  # same lanes, spaced 2 apart (free carrier channels between lanes)
    LAYOUTS[k + '2'] = {n: (2 * y, 2 * z) for n, (y, z) in LAYOUTS[k].items()}
def build(layout, xoff=None):
    L = LAYOUTS[layout]; d = Design()
    for b, w in WORDS.items(): d.body(b, W(w), MAT[b])
    for lane, (y, z) in L.items():
        b = lane[0]; x0 = (xoff or {}).get(lane, 0)
        d.glue(b, (x0, y, z))
    for b, t, kind, lane in PIST:
        y, z = L[lane]; c = ((xoff or {}).get(lane, 0), y, z); B = d.bodies[b]
        if kind == 'push': d.piston(f'{b}{t}p', False, t, sx(B.pos(c, t), -1), b)
        else: d.piston(f'{b}{t}s', True, (t - 1) % 6, sx(B.pos(c, t or 6), 2), b)
    return d
if __name__ == '__main__':
    from collections import Counter
    d = build(sys.argv[1])
    e = d.check()
    print(Counter(x[0] for x in e))
    for x in e:
        if x[0] not in ('no_carrier', 'power'): print(x)
    pickle.dump(d, open(HERE / f'f1_{sys.argv[1]}.pkl', 'wb'))
