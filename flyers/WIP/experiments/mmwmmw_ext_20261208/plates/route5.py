import sys, time
sys.path.insert(0, '../../../../../tools')
from scan5 import *
from spacetime_route import route
CH = [('push', 'HB1', (1, -2, 0), 'T4', ('T4', (0, -1, 0))), ('pull', 'HB2', (1, -1, -1), 'T4', ('T4', (0, -1, 0))),
      ('push', 'QB1', (1, -2, 1), 'Q', ('Q', (0, -1, 0))), ('pull', 'QB2', (0, -1, 1), 'Q', ('Q', (1, 0, 0)))]
def make(ch=CH):
    D = base(); mods(D, ch); return D
def tie_for(d):
    def tie(b, p):
        b2 = IMG[b]; q = S(p)
        return (b2, (q[0] - d.bodies[b2].D[3], q[1], q[2]))
    return tie
BOX = {'P': ((-3, 6), (-4, 4), (-3, 3)), 'Q': ((-4, 7), (-4, 4), (-3, 3)),
       'T1': ((-5, 6), (-2, 4), (-3, 3)), 'T4': ((-5, 6), (-4, 2), (-3, 3))}
if __name__ == '__main__':
    D = make(); d = D.d
    print('base errors', errs(d))
    T = time.time()
    sol = route(d, BOX, budget=float(sys.argv[1]) if len(sys.argv) > 1 else 3.0, tie=tie_for(d), first='first' in sys.argv)
    print(sol, round(time.time() - T, 1))
    if sol:
        print({k: len(v.cells) for k, v in d.bodies.items()}); print(d.check())
