import sys, time, pickle
sys.path.insert(0, '../../../../../tools')
from d6s import *
import importlib
from spacetime_route import route
def tie(b, c):
    w, w2 = WORDS[b], WORDS[SIG[b]]
    q = S(c)
    return SIG[b], sx(q, -Dw(word(w2), 3))
PICK = sys.argv[-1] if sys.argv[-1].startswith('d6pick') else 'd6pick4'
def mods():
    return importlib.import_module(PICK).MODS
C0 = []
def ext(d):
    for k, b in d.bodies.items():
        cs = list(b.cells); print(k, len(cs), [(min(c[i] for c in cs), max(c[i] for c in cs)) for i in range(3)])
EXTRA = {}
if __name__ == '__main__':
    A = build(C0 + mods()); d = A.d
    ext(d)
    e = d.check(); print('errs', [x for x in e if x[0] != 'no_carrier'][:3])
    print('no_carrier', sorted({(q[2], q[1]) for q in e if q[0] == 'no_carrier'}))
    m = int(sys.argv[2]) if len(sys.argv) > 2 else 1
    box = {}
    for k, b in d.bodies.items():
        cs = list(b.cells) + [p.P[0] for p in d.pistons if HOST.get(p.f) == k]
        for p in d.pistons:
            if p.f in HOST: continue
            for t, o in (carriable(A, p.name, first=True) or {}).items():
                cs += [c for bb, c in o if bb == k]
        box[k] = tuple((min(c[i] for c in cs) - m, max(c[i] for c in cs) + m) for i in range(3))
    for k, v in (EXTRA if len(sys.argv) <= 3 else eval(sys.argv[3])).items(): box[k] = v
    print(box)
    T = time.time()
    sol = route(d, box, budget=float(sys.argv[1]) if len(sys.argv) > 1 else 4.0, tie=tie, conn='lazy')
    print(sol, round(time.time() - T, 1))
    if sol:
        print({k: len(v.cells) for k, v in d.bodies.items()}); pickle.dump(d, open('d6_sol.pkl', 'wb'))
