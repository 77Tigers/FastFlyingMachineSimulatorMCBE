"""Closed machine c3: three mmwmmw plates (P rests 1,4 / Q 2,5 / R 0,3) and the three even-window towers
(W01 / W23 / W45), every move made inside the machine.  Plates as in w3 (clamp + rigid pull + hopper); each tower
has the same pattern one level up (race rule: a tower's last three moves are pulls):
  W01 (moves 2,3,4,5): clamp by W23 at f2, f3 hopper (last carrier R), rigid pull f4 on W45;
  W23 (moves 4,5,0,1): clamp by W45 at f4, f5 hopper (last carrier Q), rigid pull f0 on W01;
  W45 (moves 0,1,2,3): clamp by W01 at f0, f1 hopper (last carrier P), rigid pull f2 on W23.
Layout (env C3LAY, from lay3.py): per body an x-line core (RB, G, G, G, RB) at (y, z) with a clamp lane; per tower
a rod (host cells for its two clamps) at (y, z); core and rod of a tower joined by glue (connector if 2 apart)."""
import sys, os, json, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / 'plates'))
from geo import Design, DIRS, add, sx, word, mmwmmw, tower
X = (1, 0, 0)
LAT = [(0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)]
WORDS = {'P': mmwmmw(1), 'Q': mmwmmw(2), 'R': mmwmmw(0), 'W01': tower(0), 'W23': tower(2), 'W45': tower(4)}
MATS = {'P': 'S', 'Q': 'S', 'R': 'S', 'W01': 'H', 'W23': 'H', 'W45': 'H'}
MATS.update(json.loads(os.environ.get('C3MATS', '{}')))
CLAMP = {'P': ('W23', 2), 'Q': ('W01', 0), 'R': ('W45', 4), 'W01': ('W23', 2), 'W23': ('W45', 4), 'W45': ('W01', 0)}
HOST = {0: 'W01', 2: 'W23', 4: 'W45'}
LAY = json.loads(os.environ.get('C3LAY', '{}'))
ROD = os.environ.get('C3ROD', 'bar')
def Dw(w, s): return 4 * (s // 6) + sum(w[:s % 6])

class C3:
    def __init__(self):
        self.d = d = Design(); self.w = {}
        for b, s in WORDS.items():
            self.w[b] = word(s); d.body(b, self.w[b], MATS[b])
        core, lane, rod = LAY['core'], LAY['lane'], LAY['rod']
        for b in WORDS:
            (y, z), (ly, lz) = core[b], lane[b]
            host, s = CLAMP[b]
            o = lambda x, k: (x, y + k * ly, z + k * lz)
            self.cell(b, s, o(1, 0), o(2, 0), o(3, 0), o(1, 1))
            self.cell(b, s, o(0, 0), o(4, 0), kind='R')
            self.d.piston(b + 'p', False, s % 6, o(0, 1), b); self.d.piston(b + 's', True, s % 6, o(4, 1), b)
            self.cell(host, s, *([o(x, 2) for x in range(5)] if ROD == 'line' else [o(0, 2), o(4, 2)]))
        # tower core <-> rod: left to the router (their x phases differ per tower)
    def cell(self, b, s, *ps, kind='G'):
        c = self.d.bodies[b].cells
        for p in ps:
            q = sx(p, -Dw(self.w[b], s))
            new = ('G',) if kind == 'G' else ('R',) if kind == 'R' else ('O', kind[1])
            if q in c and c[q] != new: raise ValueError('cell kind clash')
            c[q] = new
        return self
    def mod(self, name, st, f, p, v, pw):
        self.d.piston(name, st, f % 6, p, v)
        self.cell(v, f + 1, sx(p, -2)) if st else self.cell(v, f, add(p, X))
        if pw:
            q = add(p, pw[1])
            if len(pw) == 2: self.cell(pw[0], f, q, kind='R')
            else: self.cell(pw[0], f, q, kind=('O', DIRS.index(tuple(-c for c in pw[1]))))
        return self

def errs(d): return [e for e in d.check() if e[0] != 'no_carrier']
def build(mods):
    A = C3()
    for m in mods: A.mod(*m)
    return A

if __name__ == '__main__':
    A = build([]); d = A.d
    e = errs(d)
    print(len(e), 'errors', sorted({x[0] for x in e}), e[:6])
    d.report()
