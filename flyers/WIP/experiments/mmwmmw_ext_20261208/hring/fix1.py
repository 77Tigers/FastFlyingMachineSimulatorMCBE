"""For one piston with missing carries: try every single glue cell of (a) an existing body or (b) a new 1-cell body of
any four-move word, both materials, that fixes at least one missing slot without new errors."""
import sys, pickle, pathlib, copy, itertools
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[5] / 'tools'))
from spacetime import nb, sx
from v1add import errset
WORDS = [tuple(1 if i in c else 0 for i in range(6)) for c in itertools.combinations(range(6), 4)]

def tries(d, pname, slots):
    P = {p.name: p for p in d.instantiate()}
    p = P[pname]
    base = errset(d)
    out = []
    for t in slots:
        for q in nb(p.P[t]):
            if q[0] != p.P[t][0] and q != sx(p.P[t], -1): continue
            for b in d.bodies.values():               # existing body
                if not b.word[t]: continue
                c0 = sx(q, -b.D[t])
                if c0 in b.cells: continue
                d2 = copy.deepcopy(d); d2.glue(b.name, c0)
                e = errset(d2)
                if not (e - base) and (base - e): out.append(('add', b.name, c0, len(base - e)))
            for w in WORDS:
                if not w[t]: continue
                Dt = sum(w[:t]); c0 = sx(q, -Dt)
                for m in 'SH':
                    d2 = copy.deepcopy(d); name = 'g_' + pname + '_' + ''.join('m' if x else 'w' for x in w)
                    d2.body(name, w, m); d2.glue(name, c0)
                    e = errset(d2)
                    if not (e - base) and (base - e): out.append(('new', name, m, c0, len(base - e)))
    return out

if __name__ == '__main__':
    d = pickle.load(open(sys.argv[1], 'rb'))
    pn = sys.argv[2]; slots = [int(x) for x in sys.argv[3].split(',')]
    for o in tries(d, pn, slots): print(o)
