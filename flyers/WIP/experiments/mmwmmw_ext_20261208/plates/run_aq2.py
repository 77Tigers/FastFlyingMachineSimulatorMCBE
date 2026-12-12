"""Unit AQ' (aq2.py / aq2_route.py) with the routed glue fixed: two mmwmmw plates (P class 0 rigidly clamped,
Q class 2 hopper-driven) from two prescribed towers.  Export + run the extension contract."""
import sys
sys.path.insert(0, '../../../../../tools')
from aq2_route import make
from spacetime_contract import export
SOL = {'P': [(-1, -2, 1), (-1, -2, 2), (-1, -1, 2), (0, -2, 1), (1, -2, 1), (2, -2, 1), (3, -2, 1), (3, -1, 1)],
       'Q': [(-3, -1, 1), (-3, 0, 1), (-3, 0, 3), (-3, 1, 1), (-2, 0, 3), (-1, 0, 3), (0, -1, 2), (0, -1, 3), (0, 0, 3),
             (1, 0, 3), (2, 0, 3), (3, 0, 3)],
       'T1': [(0, 2, 1)], 'T4': []}
def build():
    A = make(); d = A.d
    for b, ps in SOL.items():
        for p in ps: d.bodies[b].cells[p] = ('G',)
    return d
if __name__ == '__main__':
    d = build()
    print('errors', d.check())
    d.report()
    res = export(d, 'out_aq2', inputs={'T1': 12, 'T4': 12}, outputs=['P', 'Q'], limit=30,
                 samples='--samples' in sys.argv, name='unitAQ2')
    for k, v in res.items(): print(k, v[0]); print(v[1])
