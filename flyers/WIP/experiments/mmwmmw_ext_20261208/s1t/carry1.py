"""For each missing S1 duty of s1base.pkl (sticky s in its u2 slot), the 1-cell carrier bodies that fix it cleanly:
word (all 15 four-move words), material, position (any side of the sticky at that slot start except its face).
usage: python carry1.py [--b | --c | --pkl DESIGN.pkl] [--words T0,T2,T4]"""
import sys, pickle, pathlib, itertools
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[5] / 'tools'))
import spacetime
from spacetime import nb, sx
from slot_closure import PRESETS
inv = {v: k for k, v in PRESETS.items()}
V = 'c' if '--c' in sys.argv else 'b' if '--b' in sys.argv else ''
SRC = sys.argv[sys.argv.index('--pkl') + 1] if '--pkl' in sys.argv else f's1base{"_" + V if V else ""}.pkl'
if '--pkl' in sys.argv: V = pathlib.Path(SRC).stem
d = pickle.load(open(SRC, 'rb'))
base = d.check(); bk = {repr(e) for e in base}
duties = [(e[2], e[1], e[3]) for e in base if e[0] == 'no_carrier']
if '--pkl' in sys.argv and '--all' not in sys.argv: duties = [x for x in duties if x[0][1] in '012' and len(x[0]) == 4]
W = [''.join(w) for w in itertools.product('mw', repeat=6) if w.count('m') == 4]
if '--words' in sys.argv: W = [PRESETS.get(k, k) for k in sys.argv[sys.argv.index('--words') + 1].split(',')]
res = {}
for s, t, pos in duties:
    p = [q for q in d.pistons if q.name == s][0]
    out = []
    for q in nb(pos):
        if q == sx(pos, p.face): continue
        for w in W:
            for mat in 'SH':
                B = d.body('C', tuple(1 if c == 'm' else 0 for c in w), mat)
                B.cells[(q[0] - B.D[t], q[1], q[2])] = ('G',)
                e = d.check(); del d.bodies['C']
                new = [x for x in e if repr(x) not in bk]
                gone = [x for x in base if x not in e]
                if not new and any(x[0] == 'no_carrier' and x[2] == s for x in gone):
                    out.append((inv.get(w, w), mat, (q[0] - B.D[t], q[1], q[2]), len(gone)))
    res[s] = out
    print(s, 'slot', t, 'at', pos, ':', ' '.join(f'{w}/{m}{c}{"*" + str(g) if g > 1 else ""}' for w, m, c, g in out) or 'NONE')
pickle.dump(res, open(f'carry1{"_" + V if V else ""}.pkl', 'wb'))
