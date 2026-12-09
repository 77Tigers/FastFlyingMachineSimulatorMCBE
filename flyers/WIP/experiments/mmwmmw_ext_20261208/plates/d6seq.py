"""Sequential symmetric routing of a D6 module set (each run < 5 s):
   python d6seq.py PICK init            joint carrier cells (incl. images) -> state
   python d6seq.py PICK gen B [margin]  candidates of body B (+ its image body) against the current state
   python d6seq.py PICK route B [budget] [cap]   connect B (+ image) with flow connectivity, add to state
   python d6seq.py PICK show"""
import sys, time, pickle, os, importlib
from d6s import *
from d6joint2 import joint, tie
sys.path.insert(0, '../../../../../tools')
from spacetime_route import route, candidates
pick, cmd = sys.argv[1], sys.argv[2]; mods = importlib.import_module(pick).MODS
ST = f'{pick}_seq.pkl'
st = pickle.load(open(ST, 'rb')) if os.path.exists(ST) and cmd != 'init' else {'added': {}, 'cand': {}}
A = build(mods); d = A.d
for (b, c) in st['added'].items() if False else []: pass
for b, cs in st['added'].items():
    for c in cs: d.bodies[b].cells[c] = ('G',)
def comps(b):
    B = d.bodies[b]; g = [c for c, k in B.cells.items() if k[0] == 'G']; seen = set(); n = 0
    for c0 in g:
        if c0 in seen: continue
        n += 1; st_ = [c0]; seen.add(c0)
        while st_:
            c = st_.pop()
            for q in [add(c, e) for e in [(1,0,0),(-1,0,0),(0,1,0),(0,-1,0),(0,0,1),(0,0,-1)]]:
                if q in B.cells and B.cells[q][0] == 'G' and q not in seen: seen.add(q); st_.append(q)
    loose = [c for c, k in B.cells.items() if k[0] != 'G' and not any(add(c, e) in seen for e in [(1,0,0),(-1,0,0),(0,1,0),(0,-1,0),(0,0,1),(0,0,-1)])]
    return n, len(loose)
T = time.time()
if cmd == 'init':
    if os.environ.get('D6JL'):
        from d6jl import jointL
        ok, car, L = jointL(mods, budget=3.0); print('jointL', ok, L)
    else: ok, car = joint(mods, budget=3.0); print('joint', ok, len(car))
    for b, c in car: st['added'].setdefault(b, []).append(c)
elif cmd == 'gen':
    b = sys.argv[3]; m = int(sys.argv[4]) if len(sys.argv) > 4 else 2
    B = d.bodies[b]; cs = list(B.cells)
    bx = tuple((min(c[i] for c in cs) - m, max(c[i] for c in cs) + m) for i in range(3))
    st['cand'][b] = candidates(d, b, bx); print(b, bx, len(st['cand'][b]), round(time.time() - T, 1))
elif cmd == 'route':
    b = sys.argv[3]; b2 = SIG[b]; bud = float(sys.argv[4]) if len(sys.argv) > 4 else 4.0
    cand = dict(st['cand'][b]); cand.update(st['cand'].get(b2, {}))
    caps = {b: int(sys.argv[5]), b2: int(sys.argv[5])} if len(sys.argv) > 5 else None
    sol = route(d, {}, budget=bud, tie=tie, conn=[b, b2], cand=cand, carry=False, caps=caps)
    print(sol, round(time.time() - T, 1))
    if sol:
        for bb, ps in sol.items():
            if ps: st['added'].setdefault(bb, []).extend(ps)
        st['cand'] = {}
print({k: (len(v.cells), comps(k)) for k, v in d.bodies.items()}, 'errs', len(errs(d)), 'no_carrier', len([e for e in d.check() if e[0] == 'no_carrier']))
pickle.dump(st, open(ST, 'wb'))
