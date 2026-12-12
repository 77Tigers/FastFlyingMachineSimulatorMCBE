"""Sequential routing of a w3 module pick (each run < 5 s, state PICK_seq.pkl):
   python w3seq.py PICK init | gen B [margin] | route B [budget] [cap] | show"""
import sys, time, pickle, os, importlib, io, contextlib
sys.path.insert(0, os.getcwd()); sys.path.insert(1, os.path.dirname(os.path.abspath(__file__)))
from w3j import *
from spacetime_route import route, candidates
pick, cmd = sys.argv[1], sys.argv[2]; mods = importlib.import_module(pick).MODS
ST = f'{pick}_seq.pkl'
st = pickle.load(open(ST, 'rb')) if os.path.exists(ST) and cmd != 'init' else {'added': {}, 'cand': {}}
A = build(mods); d = A.d
for b, cs in st['added'].items():
    for c in cs: d.bodies[b].cells[c] = ('G',)
E6 = [(1,0,0),(-1,0,0),(0,1,0),(0,-1,0),(0,0,1),(0,0,-1)]
def comps(b):
    B = d.bodies[b]; g = [c for c, k in B.cells.items() if k[0] == 'G']; seen = set(); n = 0
    for c0 in g:
        if c0 in seen: continue
        n += 1; s_ = [c0]; seen.add(c0)
        while s_:
            c = s_.pop()
            for q in [add(c, e) for e in E6]:
                if q in B.cells and B.cells[q][0] == 'G' and q not in seen: seen.add(q); s_.append(q)
    loose = [c for c, k in B.cells.items() if k[0] != 'G' and not any(add(c, e) in seen for e in E6)]
    return n, len(loose)
T = time.time()
if cmd == 'init':
    ok, car, L = jointL(mods, budget=3.0); print('jointL', ok, L)
    for b, c in car: st['added'].setdefault(b, []).append(c)
elif cmd == 'gen':
    b = sys.argv[3]; m = int(sys.argv[4]) if len(sys.argv) > 4 else 2
    cs = list(d.bodies[b].cells)
    bx = tuple((min(c[i] for c in cs) - m, max(c[i] for c in cs) + m) for i in range(3))
    st['cand'][b] = candidates(d, b, bx) if not os.environ.get('W3KEEP') else {**st['cand'].get('ALL', {}), **candidates(d, b, bx)}
    print(b, bx, len(st['cand'][b]), round(time.time() - T, 1))
    if os.environ.get('W3KEEP'): st['cand']['ALL'] = st['cand'].pop(b)
elif cmd == 'route':
    b = sys.argv[3]; bud = float(sys.argv[4]) if len(sys.argv) > 4 else 4.0
    caps = {b: int(sys.argv[5])} if len(sys.argv) > 5 else None
    sol = route(d, {}, budget=bud, conn=[b], cand=dict(st['cand'][b]), carry=False, caps=caps, verbose=False, minload=bool(os.environ.get('W3MINLOAD')))
    print(b, sol and len(sol.get(b, [])), round(time.time() - T, 1))
    if sol:
        for bb, ps in sol.items():
            if ps: st['added'].setdefault(bb, []).extend(ps)
        st['cand'] = {}
elif cmd == 'rip':
    # rip-up and re-route one body with the others fixed: python w3seq.py PICK rip B [margin] [cap]
    b = sys.argv[3]; m = int(sys.argv[4]) if len(sys.argv) > 4 else 1
    old = st['added'].get(b, [])
    for c in old: del d.bodies[b].cells[c]
    cs = list(d.bodies[b].cells)
    bx = tuple((min(c[i] for c in cs) - m, max(c[i] for c in cs) + m) for i in range(3))
    cand = candidates(d, b, bx)
    caps = {b: int(sys.argv[5])} if len(sys.argv) > 5 else {b: len(cs) + len(old) - 1}
    sol = route(d, {}, budget=4.6 - (time.time() - T), conn=[b], cand=cand, carry=True, caps=caps, verbose=False)
    if sol and not any(sol[bb] for bb in sol if bb != b):
        st['added'][b] = sol[b]; print(b, len(old), '->', len(sol[b]), round(time.time() - T, 1))
    else: print(b, 'no improvement', round(time.time() - T, 1))
elif cmd == 'lazy':
    bud = float(sys.argv[3]) if len(sys.argv) > 3 else 4.5
    sol = route(d, {}, budget=bud, conn='lazy', cand=dict(st['cand']['ALL']), carry=False, verbose=True)
    print(sol and {b: len(v) for b, v in sol.items()}, round(time.time() - T, 1))
    if sol:
        for bb, ps in sol.items():
            if ps: st['added'].setdefault(bb, []).extend(ps)
        st['cand'] = {}
elif cmd == 'show':
    e = d.check(); buf = io.StringIO()
    with contextlib.redirect_stdout(buf): d.report()
    print(pick, 'errors', len(e), sorted({x[0] for x in e}), {k: comps(k) for k in d.bodies}); print(buf.getvalue())
pickle.dump(st, open(ST, 'wb'))
