"""Sheet stacks for a 4-word W cluster (no symmetry): body k is one yz sheet at local x = 0, world x = s_k + D_k[t]
at the start of slot t; every lane pierces every sheet; a sheet either touches a lane (a cell beside it, carrying the
piston in every slot that starts at its level and in which both move) or has a hole there.  Rules as in sheet1d.py
(fire-slot rule: no touch if the sheet moves in f and starts f at the piston's level, except a pusher's own victim).
Each piston picks a set of touches whose carried slots are exactly its moving slots; minimise the largest rider
count (CP-SAT over all pistons of one (offsets, template) choice, only for choices where every piston has a cover).
usage: python sheet4.py [WORDS] [R]   WORDS default wmwmmm,mmmwmw,mwmwmm,wmmmwm"""
import itertools, sys, time
t0 = time.time()
WORDS = (sys.argv[1] if len(sys.argv) > 1 else 'wmwmmm,mmmwmw,mwmwmm,wmmmwm').split(',')
R = int(sys.argv[2]) if len(sys.argv) > 2 else 3
WD = [[1 if c == 'm' else 0 for c in w] for w in WORDS]
D = [[sum(w[:t]) for t in range(7)] for w in WD]
K = len(WD)


def ptrack(f, x_f):
    mv = lambda t: 0 if t % 6 in (f, (f + 1) % 6) else 1
    g = {f: x_f}
    for t in range(f + 1, 7): g[t] = g[t - 1] + mv(t - 1)
    for t in range(f - 1, -1, -1): g[t] = g[t + 1] - mv(t)
    return [g[t] for t in range(6)], [mv(t) for t in range(6)]


def moves(j):
    out = []
    for t in range(6):
        if not WD[j][t]: continue
        ks = [('pull', (t - 1) % 6)] + ([('push', t)] if not WD[j][(t - 1) % 6] else [])
        out.append(ks)
    return out


def touch_opts(s, j, kind, f):
    xf = s[j] + D[j][f] + (-1 if kind == 'push' else 3)
    xs, mv = ptrack(f, xf)
    need = frozenset(t for t in range(6) if mv[t])
    opts = []
    for k in range(K):
        lev = [s[k] + D[k][t] for t in range(6)]
        meet = [t for t in range(6) if lev[t] == xs[t]]
        if not meet: continue
        if f in meet and WD[k][f] and not (kind == 'push' and k == j): continue
        car = frozenset(t for t in meet if WD[k][t] and mv[t])
        if car: opts.append((k, car))
    return need, opts


def covers(need, opts):
    out = []
    for n in range(1, len(opts) + 1):
        for c in itertools.combinations(opts, n):
            u = frozenset().union(*(o[1] for o in c))
            if u != need: continue
            if any(frozenset().union(*(o[1] for o in c if o is not p)) == need for p in c): continue
            out.append(c)
    return out


MV = [moves(j) for j in range(K)]
results = []
for rest in itertools.product(range(-R, R + 1), repeat=K - 1):
    s = (0,) + rest
    # per (body, move) the alternatives that have a cover
    alts = []
    ok = True
    for j in range(K):
        for ks in MV[j]:
            a = []
            for kind, f in ks:
                need, opts = touch_opts(s, j, kind, f)
                for c in covers(need, opts): a.append((j, kind, f, c))
            if not a: ok = False; break
            alts.append(a)
        if not ok: break
    if not ok: continue
    # quick floor: greedy lower bound skipped; exact small search by CP-SAT
    from ortools.sat.python import cp_model
    m = cp_model.CpModel(); rid = {}; X = []
    for a in alts:
        vs = [m.NewBoolVar('') for _ in a]; m.AddExactlyOne(vs); X.append(vs)
        for v, (j, kind, f, c) in zip(vs, a):
            for k, car in c:
                for t in car: rid.setdefault((k, t), []).append(v)
    M = m.NewIntVar(0, 30, 'M')
    for xs in rid.values(): m.Add(sum(xs) <= M)
    m.Minimize(M)
    sol = cp_model.CpSolver(); sol.parameters.max_time_in_seconds = 0.5; sol.parameters.num_workers = 1
    st = sol.Solve(m)
    if st in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        plan = [a[[sol.Value(v) for v in vs].index(1)] for a, vs in zip(alts, X)]
        results.append((sol.Value(M), s, plan))
    if time.time() - t0 > 4.5: print('time limit'); break
results.sort(key=lambda r: r[0])
print(len(results), 'feasible stacks', f'{time.time() - t0:.1f}s')
for M, s, plan in results[:3]:
    print('max riders', M, 'offsets', s)
    for j, kind, f, c in plan: print(f'   {WORDS[j]}: {kind} fired {f} touches ' + ' '.join(f'{WORDS[k]}{sorted(car)}' for k, car in c))
