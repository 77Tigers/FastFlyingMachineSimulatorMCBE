"""Pipeline for w3.py (each run < 5 s, state in W3PK):
   python w3j.py cand M x0 x1          module candidates (errors-free, hostable / carriable), keeps the best K
   python w3j.py ls init [seed] | ls step [seed]   local search over the module tuple, cost = load estimate
   python w3j.py show                  best tuple + per-(body, slot) load estimate
   python w3j.py write PICK            MODS file for the router"""
import sys, os, time, pickle, random, copy, pathlib, json
import importlib as _il
sys.path.insert(0, os.getcwd()); sys.path.insert(1, str(pathlib.Path(__file__).resolve().parent))
_B = _il.import_module(os.environ.get('W3B', 'w3')); globals().update({k: v for k, v in vars(_B).items() if not k.startswith('__')})
from spacetime import nb as _nb
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[5] / "tools"))
from spacetime_route import NB6
from ortools.sat.python import cp_model
ONLY = {k: [tuple(p) for p in v] for k, v in json.loads(os.environ.get('W3ONLY', '{}')).items()}
def allowed(c): return c[1][0] not in ONLY or c[1][3] in ONLY[c[1][0]]
PK = os.environ.get('W3PK', 'w3.pkl'); GMAX = int(os.environ.get('W3GAP', '99')); K = int(os.environ.get('W3K', '60'))
POW = [(b, o) for b in WORDS for o in (0, 1)]
SPEC = {'Pr': (True, 4, 'P'), 'Ph': (True, 5, 'P'), 'Qr': (True, 2, 'Q'), 'Qh': (True, 3, 'Q'),
        'Rr': (True, 0, 'R'), 'Rh': (True, 1, 'R')}
if os.environ.get('W3B') == 'c3':
    SPEC.update({'W01h': (True, 3, 'W01'), 'W01r': (True, 4, 'W01'), 'W23h': (True, 5, 'W23'), 'W23r': (True, 0, 'W23'),
                 'W45h': (True, 1, 'W45'), 'W45r': (True, 2, 'W45')})
REG = tuple(tuple(v) for v in json.loads(os.environ.get('W3REG', '[[-5, 5], [-2, 6]]')))

def hostable(A, name):
    d = A.d; p = [q for q in d.pistons if q.name == name][0]; h = d.bodies[HOST[p.f]]
    base = len(errs(d))
    for c in _nb(p.P[0]):
        if c in h.cells:
            if h.cells[c][0] == 'G': return True
            continue
        h.cells[c] = ('G',); ok = len(errs(d)) == base; del h.cells[c]
        if ok: return True
    return False
def carriable(A, name):
    d = A.d; p = [q for q in d.pistons if q.name == name][0]; base = len(errs(d))
    for t in range(6):
        if p.frozen(t): continue
        pos = p.P[t]; found = False
        for b, B in d.bodies.items():
            if not B.word[t]: continue
            for q in _nb(pos) + [sx(pos, -1)]:
                c = sx(q, -B.D[t])
                if c in B.cells:
                    if B.cells[c][0] == 'G': found = True; break
                    continue
                B.cells[c] = ('G',); ok = len(errs(d)) == base; del B.cells[c]
                if ok: found = True; break
            if found: break
        if not found: return False
    return True
def gap(A0, A1):
    s = 0
    for b, B1 in A1.d.bodies.items():
        old = set(A0.d.bodies[b].cells)
        for c in B1.cells:
            if c not in old: s += min((sum(abs(c[i] - o[i]) for i in range(3)) for o in old), default=5) - 1
    return s

def mst_extra(cells):
    cs = list(cells)
    if len(cs) < 2: return 0
    D = lambda a, b: sum(abs(a[i] - b[i]) for i in range(3))
    best = {c: D(c, cs[0]) for c in cs[1:]}; tot = 0
    while best:
        c = min(best, key=best.get); tot += best.pop(c) - 1
        for o in best: best[o] = min(best[o], D(o, c))
    return tot
RES = {}
CW = json.loads(os.environ.get('W3CW', '{}'))   # per-body weight of the connection estimate
def jointL(mods, budget=1.0, Lmax=None, conn=1.0):
    """carrier cells next to pistons + load objective (cells + MST estimate + riders); no real connectivity."""
    try: A = build(mods)
    except ValueError: return None, None, None
    d = A.d; base = d.check()
    if any(e[0] != 'no_carrier' for e in base): return None, None, None
    bk = {repr(e) for e in base}
    need = {(e[2], e[1]) for e in base if e[0] == 'no_carrier'}
    cells = set()
    for p in d.pistons:
        for t in range(6):
            if p.frozen(t) or (p.name, t) not in need: continue
            for q in _nb(p.P[t]) + [sx(p.P[t], -1)]:
                for b, B in d.bodies.items():
                    if B.word[t]: cells.add((b, sx(q, -B.D[t])))
    cand = {}
    for (b, c) in cells:
        B = d.bodies[b]
        if c in B.cells: continue
        B.cells[c] = ('G',); e = d.check(); del B.cells[c]
        if any(repr(x) not in bk for x in e): continue
        got = need - {(x[2], x[1]) for x in e if x[0] == 'no_carrier'}
        if got: cand[(b, c)] = got
    items = list(cand)
    def pos(b, c, t): return sx(c, d.bodies[b].D[t])
    conf = set()
    for t in range(6):
        where = {}
        for k in items: where.setdefault(pos(*k, t), []).append(k)
        for (b, c) in items:
            Pp = pos(b, c, t); mat = d.bodies[b].mat; mv = d.bodies[b].word[t]
            for k2 in where.get(Pp, []):
                if k2[0] != b: conf.add(tuple(sorted([(b, c), k2])))
            for dd in NB6:
                for k2 in where.get(add(Pp, dd), []):
                    if k2[0] == b: continue
                    if d.bodies[k2[0]].mat == mat or (mv and dd == (1, 0, 0)): conf.add(tuple(sorted([(b, c), k2])))
    m = cp_model.CpModel(); x = {k: m.NewBoolVar('') for k in items}
    for a, c in conf: m.AddBoolOr([x[a].Not(), x[c].Not()])
    for nd in need:
        fx = [x[k] for k in items if nd in cand[k]]
        m.AddBoolOr(fx) if fx else m.AddBoolOr([])
    L = m.NewIntVar(0, 300, 'L'); loads = {}
    for b, B in d.bodies.items():
        glue = [c for c, kk in B.cells.items() if kk[0] == 'G']
        mine = [k for k in items if k[0] == b]
        cb = conn * CW.get(b, 1.0)
        fx = list(B.cells); extra = int(cb * mst_extra(fx))
        dk = {k: min(sum(abs(k[1][i] - q[i]) for i in range(3)) for q in fx) - 1 for k in mine}
        for t in range(6):
            if not B.word[t]: continue
            fixed = {pos(b, c, t) for c in glue}
            r0, zs = 0, []
            for p in d.pistons:
                if p.frozen(t): continue
                ad = set(_nb(p.P[t]))
                if ad & fixed: r0 += 1; continue
                ks = [x[k] for k in mine if pos(*k, t) in ad]
                if ks:
                    z = m.NewBoolVar('')
                    for v in ks: m.AddImplication(v, z)
                    zs.append(z)
            ld = len(B.cells) + extra + sum((1 + int(cb * dk[k])) * x[k] for k in mine) + r0 + sum(zs)
            m.Add(L >= ld); loads[(b, t)] = ld
    if Lmax: m.Add(L <= Lmax)
    m.Minimize(1000 * L + sum(x.values()))
    s = cp_model.CpSolver(); s.parameters.max_time_in_seconds = budget
    r = s.Solve(m)
    if r not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        return (False if r == cp_model.INFEASIBLE else None), None, None
    RES['loads'] = {k: s.Value(v) for k, v in loads.items()}
    return True, [k for k in items if s.Value(x[k])], s.Value(L)

def load(): return pickle.load(open(PK, 'rb')) if os.path.exists(PK) else {'cand': {}}
if __name__ == '__main__':
    db = load(); T = time.time(); cmd = sys.argv[1]
    if cmd == 'cand':
        name, x0, x1 = sys.argv[2], int(sys.argv[3]), int(sys.argv[4]); st, f, v = SPEC[name]
        A0 = build([]); out = []
        pts = [(x, y, z) for x in range(x0, x1 + 1) for y in range(REG[0][0], REG[0][1] + 1) for z in range(REG[1][0], REG[1][1] + 1)]
        random.Random(0).shuffle(pts)
        for i, p in enumerate(pts):
            if time.time() - T > 3.8: print('time cap after', i, 'of', len(pts)); break
            for e in LAT + [X]:
                for b, o in POW:
                    pw = (b, e, 'O') if o else (b, e)
                    A = copy.deepcopy(A0)
                    try: A.mod(name, st, f, p, v, pw)
                    except ValueError: continue
                    if errs(A.d): continue
                    if f in HOST and f != 4 - 0 * 0 and False: pass
                    ok = hostable(A, name) if name.endswith('r') else carriable(A, name)
                    if not ok: continue
                    out.append((gap(A0, A), (name, st, f, p, v, pw)))
        allc = sorted(set(db['cand'].get(name, [])) | set(out))
        db['cand'][name] = allc[:K]; print(name, len(out), 'kept', len(db['cand'][name]), allc[:2])
    elif cmd == 'cand2':
        # victim cell on or next to the victim's existing glue (the compact placements a random scan misses)
        name = sys.argv[2]; st, f, v = SPEC[name]; A0 = build([]); out = []
        B = A0.d.bodies[v]; Dv = Dw(A0.w[v], f + 1)
        cs = {c for c, k in B.cells.items() if k[0] == 'G'}
        near = cs | {add(c, e) for c in cs for e in LAT + [X, (-1, 0, 0)] if add(c, e) not in B.cells}
        pts = [(c[0] + Dv + 2, c[1], c[2]) for c in near]
        for i, p in enumerate(pts):
            if time.time() - T > 4.0: print('time cap after', i, 'of', len(pts)); break
            for e in LAT + [X]:
                for b, o in POW:
                    pw = (b, e, 'O') if o else (b, e)
                    A = copy.deepcopy(A0)
                    try: A.mod(name, st, f, p, v, pw)
                    except ValueError: continue
                    if errs(A.d): continue
                    ok = hostable(A, name) if name.endswith('r') else carriable(A, name)
                    if ok: out.append((gap(A0, A), (name, st, f, p, v, pw)))
        allc = sorted(set(db['cand'].get(name, [])) | set(out))
        db['cand'][name] = allc[:K]; print(name, len(pts), 'points', len(out), 'found', allc[:2])
    elif cmd == 'ls':
        sub = sys.argv[2]; rnd = random.Random(int(sys.argv[3]) if len(sys.argv) > 3 else 0)
        names = list(SPEC)
        if sub == 'init':
            db['ls'] = None
            while time.time() - T < 4.0:
                mods = []
                for n in names:
                    opts = [c[1] for c in db['cand'][n] if c[0] <= GMAX and allowed(c)][:15]; rnd.shuffle(opts)
                    for mo in opts:
                        try: A = build(mods + [mo])
                        except ValueError: continue
                        if not errs(A.d): mods.append(mo); break
                    else: break
                if len(mods) < len(names): continue
                ok, sol, L = jointL(mods, budget=0.5)
                if ok: db['ls'] = {'mods': mods, 'L': L, 'tried': set()}; break
            print('init', db['ls'] and db['ls']['L'])
        else:
            S = db['ls']; mods, L = S['mods'], S['L']
            while time.time() - T < 4.0:
                i = rnd.randrange(len(mods)); opts = [c[1] for c in db['cand'][names[i]] if c[0] <= GMAX and allowed(c)]; rnd.shuffle(opts)
                for mo in opts[:8]:
                    if time.time() - T > 4.0: break
                    new = mods[:i] + [mo] + mods[i + 1:]; key = (tuple(map(repr, new)), L)
                    if key in S['tried']: continue
                    S['tried'].add(key)
                    ok, sol, L2 = jointL(new, budget=0.3, Lmax=L - (0 if rnd.random() < 0.3 else 1))
                    if ok and L2 <= L:
                        if L2 < L: print('L', L, '->', L2, names[i], mo[3], mo[5])
                        mods, L = new, L2; break
            S['mods'], S['L'] = mods, L; print('L', L, round(time.time() - T, 1))
    elif cmd == 'show':
        S = db['ls']; print(S['L']); [print(' ', m) for m in S['mods']]
        ok, sol, L = jointL(S['mods'], budget=2.0); print('L', L)
        for b in WORDS: print(b, [RES['loads'].get((b, t)) for t in range(6)])
    elif cmd == 'write':
        open(sys.argv[2] + '.py', 'w').write('MODS = ' + repr(db['ls']['mods']) + '\n')
    pickle.dump(db, open(PK, 'wb'))
