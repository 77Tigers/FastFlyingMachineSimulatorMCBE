"""Glue router for hand-made tools/spacetime.py designs: pistons, contacts and power sources are fixed by hand,
the router adds the fewest glue cells so that every body is connected and every piston has a carrier.
Also routes tools/ticktime.py designs (period d.T ticks instead of 6 slots).

    from spacetime_route import route
    sol = route(d, boxes={'TA': ((x0, x1), (y0, y1), (z0, z1)), ...}, budget=4.0)

Model (CP-SAT, one solve <= budget seconds):
  * candidate cell p for body b (slot-0 frame) is allowed when adding it alone creates no new checker error
    (no_carrier errors may disappear; they are what the glue is for);
  * every (piston, slot) without a carrier in the base design needs a chosen cell that carries it alone;
  * two candidates of different bodies conflict when they overlap at a slot start, touch with the same material,
    or one moves into the other's cell (sequential pushes);
  * each body's cells (fixed + chosen) are face-connected through glue (redstone blocks / observers are leaves),
    single-commodity flow from the body's first fixed glue cell; conn='lazy' instead solves without connectivity
    and adds cuts (a component without the root needs a chosen neighbour) until every body is connected - much
    faster on big boxes;
  * minimise the total number of added cells (optionally cap each body's cells).
The answer is re-checked with Design.check(); residual errors are turned into no-goods (up to `rounds` times).
Returns dict(body -> list of added cells) or None (infeasible / unknown within the budget)."""
from __future__ import annotations
import sys, time, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
from spacetime import add, sx
from ortools.sat.python import cp_model

NB6 = [(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)]


def _box(b):
    (x0, x1), (y0, y1), (z0, z1) = b
    return [(x, y, z) for x in range(x0, x1 + 1) for y in range(y0, y1 + 1) for z in range(z0, z1 + 1)]


def _key(e):
    return repr(e)


def route(d, boxes, budget=4.0, caps=None, rounds=10, verbose=True, ignore=('no_carrier',), tie=None, first=False, conn=True, carry=True,
          cand=None, minload=False, hint=None, maxadd=None, maxload=None, force=None):
    """tie: optional function (body, cell) -> (body, cell) or a list of them (symmetries of the design); a candidate
    and its images are chosen together.  first: stop at the first feasible answer instead of minimising.
    cand: optional precomputed candidates {(body, cell): set of (piston, slot) it carries} (see candidates());
    lets a big box be generated body by body in separate short runs.
    minload: minimise the max body load (cells + moving pistons next to its glue, per move slot) first and the
    number of added cells second, instead of the cell count alone.
    maxload: optional hard cap on that load for every body that has candidates (each of its move slots), or a dict
    body -> cap for some bodies only.
    hint: optional {body: cells} from an earlier answer, given to CP-SAT as a solution hint (warm start across
    short runs); maxadd: optional upper bound on the total number of added cells; force: candidate keys that must be
    chosen (e.g. bodies routed in an earlier short run)."""
    T0 = time.time()
    base = d.check()
    hard = [e for e in base if e[0] not in ignore]
    if hard:
        if verbose: print('base design has errors the router cannot fix:', hard[:6])
        return None
    need = {(e[2], e[1]) for e in base if e[0] == 'no_carrier'}
    basekeys = {_key(e) for e in base}
    if cand is not None:
        cand = dict(cand); boxes = {}
    else: cand = {}    # (b, p) -> set of fixed (piston, slot)
    for b, bx in boxes.items():
        body = d.bodies[b]
        for p in _box(bx):
            if p in body.cells: continue
            body.cells[p] = ('G',)
            e = d.check()
            del body.cells[p]
            new = [x for x in e if _key(x) not in basekeys]
            if new: continue
            got = {(x[2], x[1]) for x in base if x[0] == 'no_carrier'} - {(x[2], x[1]) for x in e if x[0] == 'no_carrier'}
            cand[(b, p)] = got
    T1 = time.time()
    # positions over slots
    def pos(b, p, t): return sx(p, d.bodies[b].D[t])
    items = list(cand)
    conf = set()
    for t in range(getattr(d, 'T', 6)):
        where = {}
        for (b, p) in items:
            where.setdefault(pos(b, p, t), []).append((b, p))
        fixed = {}
        for b, body in d.bodies.items():
            for p in body.cells: fixed[pos(b, p, t)] = b
        for (b, p) in items:
            P = pos(b, p, t)
            mv = d.bodies[b].word[t]
            mat = d.bodies[b].mat
            # overlap
            for (c, q) in where.get(P, []):
                if c != b: conf.add(tuple(sorted([(b, p), (c, q)])))
            for dd in NB6:
                R = add(P, dd)
                for (c, q) in where.get(R, []):
                    if c == b: continue
                    if d.bodies[c].mat == mat: conf.add(tuple(sorted([(b, p), (c, q)])))
                if mv and dd == (1, 0, 0):
                    for (c, q) in where.get(R, []):
                        if c != b: conf.add(tuple(sorted([(b, p), (c, q)])))
    T2 = time.time()
    if verbose: print(f'candidates {len(items)}  need {len(need)}  conflicts {len(conf)}  [{T1 - T0:.1f}s {T2 - T1:.1f}s]')
    nogoods = []
    cuts = []
    lazy = conn == 'lazy'
    it = 0
    while it < rounds:
        m = cp_model.CpModel()
        x = {k: m.NewBoolVar('') for k in items}
        for a, c in conf: m.AddBoolOr([x[a].Not(), x[c].Not()])
        if tie:
            for k in items:
                k2s = tie(*k)
                for k2 in (k2s if isinstance(k2s, list) else [k2s]):
                    if k2 == k: continue
                    if k2 in x: m.Add(x[k] == x[k2])
                    else: m.Add(x[k] == 0)
        if hint:
            hs = {(b, tuple(c)) for b, cs in hint.items() for c in cs}
            for k in items: m.AddHint(x[k], k in hs)
        if maxadd is not None: m.Add(sum(x.values()) <= maxadd)
        for k in (force or ()):
            if k in x: m.Add(x[k] == 1)
        for ng in nogoods: m.AddBoolOr([x[k].Not() for k in ng])
        for cut in cuts:
            if isinstance(cut, tuple):   # ('imp', key, separator): key chosen -> some separator cell chosen
                m.AddBoolOr([x[cut[1]].Not()] + [x[k] for k in cut[2]])
            else: m.AddBoolOr([x[k] for k in cut])
        for nd in (need if carry is True else [n for n in need if carry and n in carry]):
            fx = [x[k] for k in items if nd in cand[k]]
            if not fx:
                if verbose: print('no candidate carries', nd)
                return None
            m.AddBoolOr(fx)
        # connectivity per body (conn=False: diagnostics only)
        for b, body in d.bodies.items():
            if lazy or (conn is not True and (not conn or b not in conn)): continue
            fixed = [p for p, k in body.cells.items()]
            if not fixed: continue
            glue_fixed = [p for p, k in body.cells.items() if k[0] == 'G']
            if not glue_fixed: continue
            root = glue_fixed[0]
            nodes = {p: None for p in fixed}
            for (c, q) in items:
                if c == b: nodes[q] = x[(c, q)]
            N = len(nodes)
            isglue = lambda p: (p not in body.cells) or body.cells[p][0] == 'G'
            arcs = {}
            for p in nodes:
                if not isglue(p): continue
                for dd in NB6:
                    r = add(p, dd)
                    if r in nodes:
                        v = m.NewIntVar(0, N, '')
                        arcs[(p, r)] = v
                        if nodes[p] is not None: m.Add(v <= N * nodes[p])
                        if nodes[r] is not None: m.Add(v <= N * nodes[r])
            inc = {p: [] for p in nodes}; outg = {p: [] for p in nodes}
            for (a, c), v in arcs.items(): outg[a].append(v); inc[c].append(v)
            for p in nodes:
                if p == root: continue
                sel = 1 if nodes[p] is None else nodes[p]
                m.Add(sum(inc[p]) - sum(outg[p]) == sel)
            if caps and b in caps:
                m.Add(sum(x[(c, q)] for (c, q) in items if c == b) + len(fixed) <= caps[b])
        if (minload and not first) or maxload:
            Lv = m.NewIntVar(0, 1000, 'L')
            for b, body in d.bodies.items():
                mine = [k for k in items if k[0] == b]
                if not mine: continue
                glue = [p for p, k in body.cells.items() if k[0] == 'G']
                for t in range(getattr(d, 'T', 6)):
                    if not body.word[t]: continue
                    fixedpos = {pos(b, p, t) for p in glue}; r0, zs = 0, []
                    for pi in d.pistons:
                        if pi.frozen(t): continue
                        ad = set(add(pi.P[t], dd) for dd in NB6)
                        if ad & fixedpos: r0 += 1; continue
                        ks = [x[k] for k in mine if pos(*k, t) in ad]
                        if ks:
                            z = m.NewBoolVar('')
                            for v in ks: m.AddImplication(v, z)
                            zs.append(z)
                    expr = len(body.cells) + sum(x[k] for k in mine) + r0 + sum(zs)
                    m.Add(Lv >= expr)
                    if isinstance(maxload, dict) and b in maxload: m.Add(expr <= maxload[b])
            if maxload and not isinstance(maxload, dict): m.Add(Lv <= maxload)
            if minload and not first: m.Minimize(100 * Lv + sum(x.values()))
            elif not first: m.Minimize(sum(x.values()))
        elif not first: m.Minimize(sum(x.values()))
        left = budget - (time.time() - T2) if lazy else budget
        if left <= 0.05:
            if verbose: print('budget used up', f'{time.time() - T0:.1f}s')
            return None
        s = cp_model.CpSolver(); s.parameters.max_time_in_seconds = left; s.parameters.num_workers = 8
        st = s.Solve(m)
        if st not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
            if verbose: print('round', it, s.StatusName(st), f'{time.time() - T0:.1f}s')
            return None
        sol = {b: [] for b in d.bodies}
        for k in items:
            if s.Value(x[k]): sol[k[0]].append(k[1])
        if lazy:
            new = _cuts(d, sol, items)
            if new:
                cuts.extend(new)
                if verbose: print('  cuts', len(new), 'total', len(cuts), 'added', sum(map(len, sol.values())), f'{time.time() - T0:.1f}s')
                continue
        for b, ps in sol.items():
            for p in ps: d.bodies[b].cells[p] = ('G',)
        e = [er for er in d.check() if er[0] == 'no_carrier' or er[0] not in ignore]  # other ignored kinds may stay
        if verbose: print('round', it, s.StatusName(st), 'added', sum(map(len, sol.values())),
                          'bound', s.BestObjectiveBound() if not first else '-', 'errors', len(e), f'{time.time() - T0:.1f}s')
        if not e:
            return sol
        for b, ps in sol.items():
            for p in ps: del d.bodies[b].cells[p]
        # no-good: chosen cells whose position is near an error location at the error's slot
        bad = []
        for er in e:
            t = er[1] if isinstance(er[1], int) else 0
            locs = [v for v in er if isinstance(v, tuple) and len(v) == 3 and all(isinstance(u, int) for u in v)]
            for (b, p) in items:
                if not s.Value(x[(b, p)]): continue
                P = pos(b, p, t)
                if any(sum(abs(P[i] - L[i]) for i in range(3)) <= 1 for L in locs): bad.append((b, p))
        if not bad:
            if verbose: print('cannot localise', e[:4])
            return None
        nogoods.append(sorted(set(bad)))
        it += 1
    return None


def candidates(d, b, box, ignore=('no_carrier',)):
    """route()'s candidate cells of one body inside box: {(b, cell): set of (piston, slot) the cell carries}."""
    base = d.check(); basekeys = {_key(e) for e in base}
    need = {(e[2], e[1]) for e in base if e[0] == 'no_carrier'}
    body = d.bodies[b]; out = {}
    for p in _box(box):
        if p in body.cells: continue
        body.cells[p] = ('G',); e = d.check(); del body.cells[p]
        if any(_key(x) not in basekeys for x in e): continue
        out[(b, p)] = need - {(x[2], x[1]) for x in e if x[0] == 'no_carrier'}
    return out


def _cuts(d, sol, items):
    """connectivity cuts for conn='lazy'.  Components of (fixed + chosen cells; glue edges; redstone blocks /
    observers are leaves) that miss the body's root get a minimum vertex separator (over candidate cells) between
    their fixed cells and the root component's fixed cells: at least one separator cell must be chosen."""
    import networkx as nx
    cand_of = {}
    for (b, p) in items: cand_of.setdefault(b, set()).add(p)
    out = []
    INF = 10 ** 6
    for b, body in d.bodies.items():
        glue_fixed = [p for p, k in body.cells.items() if k[0] == 'G']
        if not glue_fixed: continue
        root = glue_fixed[0]
        chosen = set(sol.get(b, []))
        cells = set(body.cells) | chosen
        isglue = lambda p: p not in body.cells or body.cells[p][0] == 'G'
        comp, n = {}, 0
        for s0 in cells:
            if s0 in comp: continue
            n += 1; comp[s0] = n; st = [s0]
            while st:
                u = st.pop()
                if not isglue(u) and u != s0: continue
                for dd in NB6:
                    v = add(u, dd)
                    if v in cells and v not in comp and (isglue(u) or isglue(v)):
                        comp[v] = n; st.append(v)
        groups = {}
        for c, k in comp.items(): groups.setdefault(k, set()).add(c)
        R0 = groups[comp[root]]
        bad = [K for k, K in groups.items() if root not in K]   # components of chosen cells only count too
        if not bad: continue
        nodes = set(body.cells) | cand_of.get(b, set())
        G = nx.DiGraph()
        for v in nodes:
            G.add_edge((v, 0), (v, 1), capacity=(INF if v in body.cells else 1))
        for u in nodes:
            for dd in NB6:
                v = add(u, dd)
                if v in nodes and (isglue(u) or u in body.cells):
                    G.add_edge((u, 1), (v, 0), capacity=INF)
        for K in bad:
            H = G.copy()
            # sources: the component's fixed GLUE cells (a redstone block / observer is a leaf that may touch several
            # components and connects none of them); a component without fixed glue is cut from one chosen cell
            fixedK = [c for c in K if c in body.cells and isglue(c)]
            chosenK = sorted(c for c in K if c not in body.cells)
            if not fixedK and not chosenK: continue
            src = fixedK or [chosenK[0]]
            for c in src: H.add_edge('S', (c, 0), capacity=INF)
            if not fixedK: H.remove_edge((src[0], 0), (src[0], 1)); H.add_edge((src[0], 0), (src[0], 1), capacity=INF)
            for c in R0:
                if c in body.cells and isglue(c): H.add_edge((c, 1), 'T', capacity=INF)
            for c in nodes:   # leaves pass nothing on
                if c in body.cells and not isglue(c):
                    for dd in NB6:
                        v = add(c, dd)
                        if H.has_edge((c, 1), (v, 0)): H.remove_edge((c, 1), (v, 0))
            val, (A, Bset) = nx.minimum_cut(H, 'S', 'T')
            if val >= INF: continue   # joined through fixed glue already (cannot happen for true components)
            sep = [(b, v) for v in nodes if v not in body.cells and (v, 0) in A and (v, 1) in Bset]
            if not fixedK: out.append(('imp', (b, src[0]), sorted(sep)))   # sep empty (val 0): never connectable
            else: out.append(sorted(sep))                                   # sep empty: infeasible
    return out
