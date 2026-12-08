import sys, time
sys.path.insert(0, '../../../../../tools')
from aq2 import *
from spacetime_route import route
MODS2 = MODS + [('Q5', 5, (0, 0, 2), 'Q', ('P', (0, 0, -1), 'O')), ('Q2', 2, (4, 0, 2), 'Q', ('P', (0, 0, -1), 'O'))]
def make():
    A = build(MODS2)
    A.bod['P'].at(1, (3, 0, 1), (1, 0, 1))
    return A
BOX = {'P': ((-1, 4), (-2, 2), (0, 2)), 'Q': ((-4, 4), (-2, 2), (1, 3)), 'T1': ((-2, 5), (1, 2), (0, 2)), 'T4': ((-2, 5), (-2, -1), (0, 2))}
if __name__ == '__main__':
    A = make(); d = A.d
    print('errors', errs(d))
    e = d.check(); print('no_carrier', sorted({(q[2], q[1]) for q in e if q[0] == 'no_carrier'}))
    print('Q cells', sorted(d.bodies['Q'].cells.items()))
    T = time.time()
    sol = route(d, BOX, budget=float(sys.argv[1]) if len(sys.argv) > 1 else 3.0)
    print(sol, round(time.time() - T, 1))
    if sol:
        print({k: len(v.cells) for k, v in d.bodies.items()})
        import pickle; pickle.dump(d, open('aq2_sol.pkl', 'wb'))
