"""Unit AQ' (asymmetric): Unit A (P = M0 clamped by prescribed towers T1 / T4) + plate Q = M2 on TOP of P, moved by
  QB2  fire-0 sticky (pull at 1), carried by P in slot 5, Q's RB;
  QA2  fire-3 sticky (pull at 4), carried by P in slot 2, Q's RB;
  Q5   fire-5 sticky (pull at 0), carried by Q in 3,4 and P in 1,2, P's observer (P pulses 2,3,5,0);
  Q2   fire-2 sticky (pull at 3), carried by Q in 0,1 and P in 4,5, P's observer.
All four are pulls (Q moves 0,1,3,4: after its rests at 5 and 2 a push would also do, these avoid hopper pushers)."""
import sys, time
sys.path.insert(0, '../../../../../tools')
from geo import *
X = (1, 0, 0)
LAT = [(0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)]
DP = (0, 0, 1, 2, 2, 3)     # P's displacement at slot starts

class AQ:
    def __init__(self, qmat='H'):
        self.d = d = Design()
        self.bod = {'P': B(d, 'P', mmwmmw(0), 'S'), 'Q': B(d, 'Q', mmwmmw(2), qmat),
                    'T1': B(d, 'T1', tower(1), 'H'), 'T4': B(d, 'T4', tower(4), 'H')}
        P = self.bod['P']
        P.at(1, (1, 0, 0), (2, 0, 0), (3, 0, 0), (1, 1, 0), (1, -1, 0)); P.at(1, (0, 0, 0), (4, 0, 0), kind='R')
        d.piston('Ap', False, 1, (0, 1, 0), 'P'); d.piston('As', True, 1, (4, 1, 0), 'P')
        d.piston('Bp', False, 4, (2, -1, 0), 'P'); d.piston('Bs', True, 4, (6, -1, 0), 'P')
        self.bod['T1'].at(1, *[(x, 2, 0) for x in range(0, 5)])
        self.bod['T4'].at(4, *[(x, -2, 0) for x in range(2, 7)])
    def pull(self, name, f, pP, v, pw):
        """sticky at P-frame position pP (world at slot f = pP + DP[f]); victim contact 2 behind at slot f+1;
        pw = (body, e) RB at p+e, or (body, e, 'O') observer at p+e facing the piston."""
        p = sx(pP, DP[f % 6])
        self.d.piston(name, True, f % 6, p, v)
        self.bod[v].at(f + 1, sx(p, -2))
        q = add(p, pw[1])
        if len(pw) == 2: self.bod[pw[0]].at(f, q, kind='R')
        else: self.bod[pw[0]].at(f, q, kind=('O', DIRS.index(tuple(-c for c in pw[1]))))

def errs(d): return [e for e in d.check() if e[0] != 'no_carrier']

def build(mods):
    A = AQ()
    for m in mods: A.pull(*m)
    return A

MODS = [('QB2', 0, (1, -1, 1), 'Q', ('Q', (0, 0, 1))), ('QA2', 3, (1, 1, 1), 'Q', ('Q', (0, 0, 1)))]

def scan(name, f, chosen, region, pwb):
    out = []
    (x0, x1), (y0, y1), (z0, z1) = region
    T = time.time()
    for x in range(x0, x1 + 1):
        for y in range(y0, y1 + 1):
            for z in range(z0, z1 + 1):
                for e in LAT + [X]:
                    for b in pwb:
                        kind = (b, e, 'O') if b == 'P' else (b, e)
                        try:
                            A = build(chosen + [(name, f, (x, y, z), 'Q', kind)])
                        except Exception: continue
                        if errs(A.d): continue
                        Pc = [c for c, k in A.d.bodies['P'].cells.items() if k[0] == 'G']
                        obs = add(sx((x, y, z), DP[f]), e)
                        # observer must sit next to P glue (in P's frame at slot f)
                        ob0 = sx(obs, -DP[f])
                        dist = min(sum(abs(ob0[i] - c[i]) for i in range(3)) for c in Pc)
                        out.append((dist, (x, y, z), e))
        if time.time() - T > 4.5: print('time cap at x', x); break
    return sorted(out)

if __name__ == '__main__':
    A = build(MODS); print('errors', errs(A.d))
    e = A.d.check(); print('no_carrier', sorted({(q[2], q[1]) for q in e if q[0] == 'no_carrier'}))
    if len(sys.argv) > 1:
        name, f = sys.argv[1], int(sys.argv[2])
        chosen = MODS + [eval(a) for a in sys.argv[3:]]
        res = scan(name, f, chosen, ((-2, 5), (-2, 2), (1, 3)), ['P'])
        print(len(res)); [print(r) for r in res[:20]]
