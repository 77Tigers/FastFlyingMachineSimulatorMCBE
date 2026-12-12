"""Three mmwmmw plates driven by the three towers of a standard 3.333 bps screw (windows 0-1, 2-3, 4-5).
Every known 3.333 mmmmww engine uses only these three windows, so this unit can sit behind any of them.

Plates (slot classes): P rests 1,4 / Q rests 2,5 / R rests 0,3.  Per plate (race rule: a move right after a move
is a pull; the last carrier of a hopper firing at f moves at f-1 and rests at f):
  P: clamp by W23 at f2 (push P@2, pull P@3, Unit A pattern), rigid pull f4 on W45 (P@5), hopper pull f5 (P@0)
     whose last carrier is Q (only body moving at 4 and resting at 5);
  Q: clamp by W01 at f0, rigid pull f2 on W23 (Q@3), hopper pull f3 (Q@4) carried last by R;
  R: clamp by W45 at f4, rigid pull f0 on W01 (R@1), hopper pull f1 (R@2) carried last by P.
So the hopper carriers form the cycle P -> Q -> R -> P and each tower hosts 3 rigid pistons.

Layout (env W3LAY): plates are x-lines (RB, 3 glue, RB) with +-y arms at x=1, placed at (y, z) offsets; each clamp
lane is on one side (pistons at lane 1, tower rod at lane 2)."""
import sys, os, json, copy, time, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / 'plates'))
from geo import Design, DIRS, add, sx, word, mmwmmw, tower
X = (1, 0, 0)
LAT = [(0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)]
WORDS = {'P': mmwmmw(1), 'Q': mmwmmw(2), 'R': mmwmmw(0), 'W01': tower(0), 'W23': tower(2), 'W45': tower(4)}
MATS = {'P': 'S', 'Q': 'H', 'R': 'S', 'W01': 'S', 'W23': 'H', 'W45': 'H'}
MATS.update(json.loads(os.environ.get('W3MATS', '{}')))
CLAMP = {'P': ('W23', 2), 'Q': ('W01', 0), 'R': ('W45', 4)}
HOST = {0: 'W01', 2: 'W23', 4: 'W45'}
# (y, z) of each plate's core and its clamp lane direction (dy, dz)
LAY = {'P': ((0, 0), (0, 1)), 'Q': ((0, 3), (0, 1)), 'R': ((3, 1), (1, 0))}
if os.environ.get('W3LAY'): LAY = {k: tuple(map(tuple, v)) for k, v in json.loads(os.environ['W3LAY']).items()}
ROD = os.environ.get('W3ROD', 'line')
ARM = os.environ.get('W3ARM', '1') == '1'     # keep the plate's back arm (Unit A's second contact)
SQ = os.environ.get('W3CLAMP') == 'square'    # square clamp (Unit S): one host cell, pistons at r+a / r+b, plate RB at r
def Dw(w, s): return 4 * (s // 6) + sum(w[:s % 6])

class W3:
    def __init__(self):
        self.d = d = Design(); self.w = {}
        for b, s in WORDS.items():
            self.w[b] = word(s); d.body(b, self.w[b], MATS[b])
        for pl, ((y, z), (ly, lz)) in LAY.items():
            host, s = CLAMP[pl]
            if SQ:
                # a = lane, b = a turned +90 deg in the yz-plane (or -90 with W3SQB containing pl)
                sg = -1 if pl in os.environ.get('W3SQB', '') else 1
                a = (0, ly, lz); b = (0, -sg * lz, sg * ly); r = (0, y, z)
                self.cell(pl, s, r, kind='R'); self.cell(pl, s, add(add(r, a), X), add(r, (-3, b[1], b[2])))
                self.d.piston(pl + 'p', False, s % 6, add(r, a), pl); self.d.piston(pl + 's', True, s % 6, add(r, b), pl)
                self.cell(host, s, add(add(r, a), b))
                continue
            o = lambda x, k: (x, y + k * ly, z + k * lz)
            self.cell(pl, s, o(1, 0), o(2, 0), o(3, 0), o(1, 1), *([o(1, -1)] if ARM else []))
            self.cell(pl, s, o(0, 0), o(4, 0), kind='R')
            self.d.piston(pl + 'p', False, s % 6, o(0, 1), pl); self.d.piston(pl + 's', True, s % 6, o(4, 1), pl)
            self.cell(host, s, *[o(x, 2) for x in range(5)])
    def cell(self, b, s, *ps, kind='G'):
        c = self.d.bodies[b].cells
        for p in ps:
            q = sx(p, -Dw(self.w[b], s))
            new = ('G',) if kind == 'G' else ('R',) if kind == 'R' else ('O', kind[1])
            if q in c and c[q] != new: raise ValueError('cell kind clash')
            c[q] = new
        return self
    def mod(self, name, st, f, p, v, pw):
        """piston at p (world, start of slot f); victim cell ahead (push) or two ahead... behind (pull);
        pw = (body, e) RB or (body, e, 'O') observer at p + e, in place at slot f."""
        self.d.piston(name, st, f % 6, p, v)
        self.cell(v, f + 1, sx(p, -2)) if st else self.cell(v, f, add(p, X))
        if pw:
            q = add(p, pw[1])
            if len(pw) == 2: self.cell(pw[0], f, q, kind='R')
            else: self.cell(pw[0], f, q, kind=('O', DIRS.index(tuple(-c for c in pw[1]))))
        return self

def errs(d): return [e for e in d.check() if e[0] != 'no_carrier']
def build(mods):
    A = W3()
    for m in mods: A.mod(*m)
    return A

if __name__ == '__main__':
    A = build([]); d = A.d
    e = d.check()
    print(len(e), 'errors', sorted({x[0] for x in e}))
    print([x for x in e if x[0] != 'no_carrier'][:10])
    d.report()
