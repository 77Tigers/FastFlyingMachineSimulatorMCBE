"""Scan clean pad offsets for one victim (class v) with push-then-pull lanes, per carrier role.
Victim frame: contact x=0; columns (y,z): S=(0,0) core, L1=(1,0) P lane, L2=(0,1) Q lane, S'=(1,1),
private: L1 (2,0),(1,-1); L2 (-1,1),(0,2); S-neighbours (-1,0),(0,-1)."""
import sys
from chain import word, Dc
sys.path.insert(0, '../../../../tools')
from spacetime import Design

def victim(v, mats=('S', 'H', 'H')):
    d = Design()
    D = Dc(v)
    b = d.body('V', word(v), mats[0])
    d.glue('V', (0, 1, 0), (0, 0, 1), (0, 0, 0)); d.rb('V', (-1, 0, 0))
    f1, f2 = v + 1, v + 4
    d.piston('Pa', False, f1, (D[f1] - 1, 1, 0), 'V'); d.piston('Pb', True, f1, (D[f1] + 3, 1, 0), 'V')
    w = -4 if f2 >= 6 else 0
    d.piston('Qa', False, f2 % 6, (D[f2] - 1 + w, 0, 1), 'V'); d.piston('Qb', True, f2 % 6, (D[f2] + 3 + w, 0, 1), 'V')
    d.body('E', word(v + 2), mats[1]); d.body('C', word(v + 1), mats[2])
    return d

COLS = {"S'": (1, 1), 'pL1a': (2, 0), 'pL1b': (1, -1), 'pL2a': (-1, 1), 'pL2b': (0, 2), 'nSa': (-1, 0), 'nSb': (0, -1),
        'S': (0, 0), 'L1': (1, 0), 'L2': (0, 1)}
if __name__ == '__main__':
    v = int(sys.argv[1])
    d = victim(v)
    base = d.check()
    nc = {e for e in base if e[0] == 'no_carrier'}
    print('victim class', v, 'base other errors:', [e for e in base if e[0] != 'no_carrier'])
    for role in ('E', 'C'):
        print('== role', role, 'class', (v + 2) % 3 if role == 'E' else (v + 1) % 3)
        for cn, (y, z) in COLS.items():
            for x in range(-7, 8):
                p = (x, y, z)
                if p in d.bodies['V'].cells: continue
                d.bodies[role].cells[p] = ('G',)
                e = d.check()
                del d.bodies[role].cells[p]
                fixed = sorted((q[2], q[1]) for q in nc if q not in e)
                bad = [q for q in e if q[0] != 'no_carrier' and q not in base]
                if fixed and not bad:
                    print(f'  {cn:5s} x={x:3d} carries', fixed)
