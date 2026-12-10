"""Front engine on a region map (cross-section y, z): A = top rows z >= 6 + left column y = -1; B = bottom rows
z <= -1 + right column y = 10; C = y 0..3, z 0..5; D = y 5..9, z 0..5; the C|D line y = 4.  Lanes sit where their
two carrier regions meet (covers from tools/carry_table.py, see fplan3 below); the four triple lanes sit at the
ends of the C|D line.  Materials: A, B slime; C, D honey (A-C, A-D, B-C, B-D touch; A-B and C-D never do).
usage: python feng3.py OUT.pkl [--cand CAND.pkl x0 x1]"""
import sys, pathlib, pickle, time
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[4] / 'tools'))
from spacetime import Design, sx
W = lambda s: tuple(1 if c == 'm' else 0 for c in s)
WORDS = dict(A='wmwmmm', B='mmmwmw', C='mwmwmm', D='wmmmwm')
MAT = dict(A='S', B='S', C='H', D='H')
PIST = [('A', 1, 'pull', 'A1'), ('A', 3, 'push', 'A34'), ('A', 4, 'pull', 'A34'), ('A', 5, 'pull', 'A5'),
        ('B', 0, 'push', 'B01'), ('B', 1, 'pull', 'B01'), ('B', 2, 'pull', 'B2'), ('B', 4, 'pull', 'B4'),
        ('C', 0, 'pull', 'C0'), ('C', 2, 'push', 'C2'), ('C', 4, 'pull', 'C4'), ('C', 5, 'pull', 'C5'),
        ('D', 1, 'pull', 'D1'), ('D', 2, 'pull', 'D2'), ('D', 3, 'pull', 'D3'), ('D', 5, 'push', 'D5')]
LANE = dict(A1=(0, 5), A34=(1, 5), C2=(2, 5), C4=(0, 3),          # A|C
            B01=(9, 4), B4=(9, 3), D1=(9, 2), D5=(9, 1),          # B|D
            C5=(4, 3), D2=(4, 2),                                 # C|D
            A5=(4, 5), D3=(4, 4), B2=(4, 1), C0=(4, 0))           # triples at the ends of the C|D line
XOFF = dict(D3=3, D2=3)   # line lanes of D sit 3 ahead of C's, so C and D contacts never touch
def region(y, z):
    if (y, z) in LANE.values(): return 'L'
    if z >= 6 or (y == -1 and z >= 0): return 'A'
    if z <= -1 or (y == 10 and z <= 5): return 'B'
    if 0 <= y <= 3 and 0 <= z <= 5: return 'C'
    if 5 <= y <= 9 and 0 <= z <= 5: return 'D'
    return '.'
def build():
    d = Design()
    for b, w in WORDS.items(): d.body(b, W(w), MAT[b])
    for lane, (y, z) in LANE.items(): d.glue(lane[0], (XOFF.get(lane, 0), y, z))
    for b, t, kind, lane in PIST:
        y, z = LANE[lane]; c = (XOFF.get(lane, 0), y, z); B = d.bodies[b]
        if kind == 'push': d.piston(f'{b}{t}p', False, t, sx(B.pos(c, t), -1), b)
        else: d.piston(f'{b}{t}s', True, (t - 1) % 6, sx(B.pos(c, t or 6), 2), b)
    return d
def allowed(b, c):
    r = region(c[1], c[2]); return r in (b, 'L', '.')
if __name__ == '__main__':
    from collections import Counter
    d = build(); e = d.check(); print(Counter(x[0] for x in e))
    for x in e:
        if x[0] not in ('no_carrier', 'power'): print(x)
    pickle.dump(d, open(sys.argv[1], 'wb'))
    if '--cand' in sys.argv:
        from spacetime_route import candidates
        i = sys.argv.index('--cand'); x0, x1 = int(sys.argv[i + 2]), int(sys.argv[i + 3])
        t = time.time(); cand = {}
        for b in d.bodies:
            for k, got in candidates(d, b, ((x0, x1), (-1, 10), (-1, 7)), ignore=('no_carrier', 'power')).items():
                if allowed(k[0], k[1]): cand[k] = got
        need = {(x[2], x[1]) for x in e if x[0] == 'no_carrier'}
        print('candidates', len(cand), 'uncovered', sorted(need - set().union(*cand.values())), 'time %.1f' % (time.time() - t))
        pickle.dump(cand, open(sys.argv[i + 1], 'wb'))
