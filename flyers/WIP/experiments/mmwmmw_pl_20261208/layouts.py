"""skeleton specs for route2"""
from route2 import word, hopper_roles, box_cells

def free(box, xs=(0,)):
    (x0, x1), (y0, y1), (z0, z1) = box
    return [(x, y, z) for x in xs for y in range(y0, y1 + 1) for z in range(z0, z1 + 1)]

def ring2():
    box = ((-4, 1), (0, 4), (0, 4))
    c = free(box)
    return dict(bodies={
        '0': dict(word=word(0), mat='S', box=box, roles=hopper_roles(0, c)),
        '1': dict(word=word(1), mat='H', box=box, roles=hopper_roles(1, c)),
    })

def ring3():
    box = ((-4, 1), (0, 5), (0, 5))
    c = free(box)
    return dict(bodies={
        '0': dict(word=word(0), mat='S', box=box, roles=hopper_roles(0, c)),
        '1': dict(word=word(1), mat='H', box=box, roles=hopper_roles(1, c)),
        '2': dict(word=word(2), mat='S', box=box, roles=hopper_roles(2, c)),
    })

def ring6(w=3, h=3, gap=0, xs=(0,), xb=(-4, 1), ext=1):
    """2x3 grid of bodies in the (y,z) cross-section: top row A0 A1 A2, bottom row B2 B1 B0 (B_k = A_k rotated
    180 deg about x).  Each body box = its own cell of the grid widened by 1 into the neighbours."""
    bodies, sym = {}, []
    # grid cell (col, row): A0 (0,1) A1 (1,1) A2 (2,1); B2 (0,0) B1 (1,0) B0 (2,0)
    pos = {'A0': (0, 1), 'A1': (1, 1), 'A2': (2, 1), 'B2': (0, 0), 'B1': (1, 0), 'B0': (2, 0)}
    mats = {'A0': 'S', 'A1': 'H', 'A2': 'S', 'B0': 'H', 'B1': 'S', 'B2': 'H'}
    Sy, Sz = 3 * w - 1, 2 * h - 1
    for n, (cy, cz) in pos.items():
        y0, z0 = cy * w, cz * h
        box = (xb, (y0 - ext, y0 + w - 1 + ext), (z0 - ext, z0 + h - 1 + ext))
        inner = [(x, y, z) for x in xs for y in range(y0, y0 + w) for z in range(z0, z0 + h)]
        r = int(n[1])
        bodies[n] = dict(word=word(r), mat=mats[n], box=box, roles=hopper_roles(r, inner))
    # check boxes are symmetric
    for k in range(3):
        sym.append((f'A{k}', f'B{k}', (Sy, Sz)))
    return dict(bodies=bodies, sym=sym)

def ring6b(): return ring6(w=3, h=3, ext=2)
def ring6c(): return ring6(w=4, h=3, ext=1)

def ring6p(w=4, h=4, ext=2, xb=(-5, 1)):
    s = ring6(w=w, h=h, ext=ext, xb=xb)
    # cycle A0 A1 A2 B0 B1 B2: C = next, E = previous
    cyc = ['A0', 'A1', 'A2', 'B0', 'B1', 'B2']
    s['plan'] = {b: (cyc[(i + 1) % 6], cyc[(i - 1) % 6]) for i, b in enumerate(cyc)}
    return s

def ring3p(ext=2, xb=(-5, 1)):
    box = (xb, (0, 6), (0, 6))
    c = free(((0, 0), (0, 6), (0, 6)))
    s = dict(bodies={
        '0': dict(word=word(0), mat='S', box=box, roles=hopper_roles(0, c)),
        '1': dict(word=word(1), mat='H', box=box, roles=hopper_roles(1, c)),
        '2': dict(word=word(2), mat='S', box=box, roles=hopper_roles(2, c)),
    })
    s['plan'] = {'0': ('1', '2'), '1': ('2', '0'), '2': ('0', '1')}
    return s

def ring6d(w=4, h=4, ext=3, xb=(-5, 1)):
    """2x3 grid, each body's 4 lanes on a diagonal of its region: C side towards its C neighbour, E side towards E.
    A0: C right, E below -> '\' ; A1: C right, E left -> '\' ; A2: C below, E left -> '/'."""
    pos = {'A0': (0, 1), 'A1': (1, 1), 'A2': (2, 1), 'B2': (0, 0), 'B1': (1, 0), 'B0': (2, 0)}
    mats = {'A0': 'S', 'A1': 'H', 'A2': 'S', 'B0': 'H', 'B1': 'S', 'B2': 'H'}
    Sy, Sz = 3 * w - 1, 2 * h - 1
    diag = {'A0': '\\', 'A1': '\\', 'A2': '/'}
    lanes = {}
    for n in ('A0', 'A1', 'A2'):
        cy, cz = pos[n]; y0, z0 = cy * w, cz * h
        if diag[n] == '/': L = [(0, y0 + i, z0 + i) for i in range(4)]
        else: L = [(0, y0 + i, z0 + h - 1 - i) for i in range(4)]
        lanes[n] = L
        lanes['B' + n[1]] = [(0, Sy - y, Sz - z) for (_, y, z) in L]
    bodies = {}
    for n, (cy, cz) in pos.items():
        y0, z0 = cy * w, cz * h
        box = (xb, (y0 - ext, y0 + w - 1 + ext), (z0 - ext, z0 + h - 1 + ext))
        r = int(n[1])
        bodies[n] = dict(word=word(r), mat=mats[n], box=box, roles=hopper_roles(r, lanes[n]))
    cyc = ['A0', 'A1', 'A2', 'B0', 'B1', 'B2']
    plan = {b: (cyc[(i + 1) % 6], cyc[(i - 1) % 6]) for i, b in enumerate(cyc)}
    return dict(bodies=bodies, sym=[(f'A{k}', f'B{k}', (Sy, Sz)) for k in range(3)], plan2=plan)

def ring6plus(sp=3, ext=2, xb=(-5, 1), hard=True, plan=True, fixroles=None):
    """2x3 grid of plus-shaped lane groups (centre + 4 arms = the 4 lanes, roles chosen by the router)."""
    from route2 import ALL6
    pos = {'A0': (0, 1), 'A1': (1, 1), 'A2': (2, 1), 'B2': (0, 0), 'B1': (1, 0), 'B0': (2, 0)}
    mats = {'A0': 'S', 'A1': 'H', 'A2': 'S', 'B0': 'H', 'B1': 'S', 'B2': 'H'}
    cen = {n: (1 + sp * cy, 1 + sp * cz) for n, (cy, cz) in pos.items()}
    Sy = cen['A0'][0] + cen['B0'][0]; Sz = cen['A0'][1] + cen['B0'][1]
    bodies = {}
    for n, (y, z) in cen.items():
        arms = [(0, y + 1, z), (0, y - 1, z), (0, y, z + 1), (0, y, z - 1)]
        box = (xb, (y - 1 - ext, y + 1 + ext), (z - 1 - ext, z + 1 + ext))
        r = int(n[1])
        roles = hopper_roles(r, arms)
        if fixroles: roles = {k: (f, [arms[fixroles[k]]]) for k, (f, _) in roles.items()}
        bodies[n] = dict(word=word(r), mat=mats[n], box=box, roles=roles, root=arms[0])
    cyc = ['A0', 'A1', 'A2', 'B0', 'B1', 'B2']
    s = dict(bodies=bodies, sym=[(f'A{k}', f'B{k}', (Sy, Sz)) for k in range(3)], hard=hard, obs_dirs=ALL6)
    if plan: s['plan2'] = {b: (cyc[(i + 1) % 6], cyc[(i - 1) % 6]) for i, b in enumerate(cyc)}
    return s

def ring6plus4(): return ring6plus(sp=4)
def ring6plus3e3(): return ring6plus(sp=3, ext=3)

def ring6m(sp=4, ext=3, xb=(-5, 1), plan=True, orient=None):
    """plus modules with fixed roles and fixed sources.  Module (offsets from centre, (y, z)):
    Pa (1,0) Qa (0,1) Pb (-1,0) Qb (0,-1); RB at x-1 on (1,1); H glue at x-1 on (-1,-1), observer behind it
    at x-2 facing +x.  orient[n] = (sy, sz) reflects the module of A bodies (B = A rotated 180 deg)."""
    from route2 import ALL6
    pos = {'A0': (0, 1), 'A1': (1, 1), 'A2': (2, 1), 'B2': (0, 0), 'B1': (1, 0), 'B0': (2, 0)}
    mats = {'A0': 'S', 'A1': 'H', 'A2': 'S', 'B0': 'H', 'B1': 'S', 'B2': 'H'}
    cen = {n: (1 + sp * cy, 1 + sp * cz) for n, (cy, cz) in pos.items()}
    Sy = cen['A0'][0] + cen['B0'][0]; Sz = cen['A0'][1] + cen['B0'][1]
    orient = orient or {}
    bodies = {}
    for n, (y, z) in cen.items():
        if n[0] == 'A': sy, sz = orient.get(n, (1, 1))
        else: sy, sz = orient.get('A' + n[1], (1, 1)); sy, sz = -sy, -sz
        P = lambda dy, dz, x=0: (x, y + sy * dy, z + sz * dz)
        r = int(n[1])
        lanes = dict(Pa=[P(1, 0)], Qa=[P(0, 1)], Pb=[P(-1, 0)], Qb=[P(0, -1)])
        dirz = 4 if sz > 0 else 5
        box = (xb, (y - 1 - ext, y + 1 + ext), (z - 1 - ext, z + 1 + ext))
        bodies[n] = dict(word=word(r), mat=mats[n], box=box, roles=hopper_roles(r, lanes), root=P(1, 0),
                         fixed_rb=[P(1, 1, -1)], fixed_obs=[(P(-1, -1, -2), 0)], req=[P(-1, -1, -1)])
    cyc = ['A0', 'A1', 'A2', 'B0', 'B1', 'B2']
    s = dict(bodies=bodies, sym=[(f'A{k}', f'B{k}', (Sy, Sz)) for k in range(3)], hard=True, obs_dirs=ALL6)
    if plan: s['plan2'] = {b: (cyc[(i + 1) % 6], cyc[(i - 1) % 6]) for i, b in enumerate(cyc)}
    return s
def ring6m5(): return ring6m(sp=4, ext=5)
def ring6m3(): return ring6m(sp=3, ext=4)

def ring3pp(xs=(0,), box=((-5, 2), (0, 5), (0, 5)), pulls=True):
    """free 3-ring, Pa / Qa may be pushers or stickies pulling (pull-twice lifecycle when both pull)."""
    c = free(box, xs)
    def roles(r):
        R = hopper_roles(r, c)
        if pulls:
            R['Pa'] = R['Pa'] + (('push', 'pull'),)
            R['Qa'] = R['Qa'] + (('push', 'pull'),)
        return R
    from route2 import ALL6
    s = dict(bodies={
        '0': dict(word=word(0), mat='S', box=box, roles=roles(0)),
        '1': dict(word=word(1), mat='H', box=box, roles=roles(1)),
        '2': dict(word=word(2), mat='S', box=box, roles=roles(2)),
    }, hard=True, obs_dirs=ALL6)
    for b in s['bodies'].values(): b['root'] = None
    return s

def from_design(path_or_design, ext=2, keep_sources=False, mats=None):
    """route2 spec from an imported Design: fixed pistons, free glue (and sources unless keep_sources)."""
    import sys, pathlib
    sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[4] / 'tools'))
    from flyer_to_spacetime import design_from_flyer
    from route2 import ALL6
    d = design_from_flyer(path_or_design)[0] if isinstance(path_or_design, str) else path_or_design
    bodies = {}
    for b in d.bodies.values():
        xs = [c[0] for c in b.cells]; ys = [c[1] for c in b.cells]; zs = [c[2] for c in b.cells]
        box = ((min(xs) - ext, max(xs) + ext), (min(ys) - ext, max(ys) + ext), (min(zs) - ext, max(zs) + ext))
        spec = dict(word=b.word, mat=b.mat, box=box, roles={})
        if keep_sources:
            spec['fixed_rb'] = [c for c, k in b.cells.items() if k[0] == 'R']
            spec['fixed_obs'] = [(c, k[1]) for c, k in b.cells.items() if k[0] == 'O']
        bodies[b.name] = spec
    # root: contact of the first pusher of each body
    for p in d.pistons:
        if not p.sticky and 'root' not in bodies[p.victim]:
            D = [sum(d.bodies[p.victim].word[:t]) for t in range(7)]
            bodies[p.victim]['root'] = (p.P[p.f][0] + 1 - D[p.f], p.P[p.f][1], p.P[p.f][2])
    return dict(bodies=bodies, fixed_pistons=list(d.pistons), hard=True, obs_dirs=ALL6)

def pl22(): return from_design('../../../bank/pl22/pull_twice_mmwmmw.flyer', ext=2)
def pl22k(): return from_design('../../../bank/pl22/pull_twice_mmwmmw.flyer', ext=2, keep_sources=True)

def pp3(xs=(0,), box=((-5, 3), (0, 5), (0, 5)), cand=None):
    """push-then-pull 3-ring: each run of a class-r body starts with a push (Pa r+1, Qa r+4) and ends with a sticky
    pull (Pb r+2, Qb r+5).  The pulled body rests right after the pull, so no sticky is touched by its own victim
    (the forced 5th rider of pull-twice); ideal riders = 4 per push, load = cells + 4."""
    c = cand or free(box, xs)
    def roles(r):
        R = hopper_roles(r, c)
        R['Pb'] = R['Pb'] + (('pull',),)
        R['Qb'] = R['Qb'] + (('pull',),)
        return R
    from route2 import ALL6
    s = dict(bodies={
        '0': dict(word=word(0), mat='S', box=box, roles=roles(0)),
        '1': dict(word=word(1), mat='H', box=box, roles=roles(1)),
        '2': dict(word=word(2), mat='S', box=box, roles=roles(2)),
    }, hard=True, obs_dirs=ALL6)
    for b in s['bodies'].values(): b['root'] = None
    return s

def pp3b(): return pp3(box=((-6, 4), (0, 6), (0, 6)))

def pp_from(path_or_design, ext=2, dx=(0,)):
    """push-then-pull re-timing of a pull-twice design: same bodies, same lanes and contact cells; each lane's run now
    starts with the push and ends with the sticky pull.  Glue and sources free.  dx: contact x offsets allowed."""
    s = from_design(path_or_design, ext=ext)
    pis = s.pop('fixed_pistons')
    for name, b in s['bodies'].items():
        w = b['word']; r = next(t for t in range(3) if not w[t])
        D = [sum(w[:t]) for t in range(7)]
        lanes = {}
        for p in pis:
            if p.victim != name or p.sticky: continue
            c = (p.P[p.f][0] + 1 - D[p.f], p.P[p.f][1], p.P[p.f][2])
            run = 'P' if (p.f - r) % 6 == 2 else 'Q'
            assert (p.f - r) % 6 in (2, 5)
            lanes[run] = [(c[0] + d, c[1], c[2]) for d in dx]
        R = hopper_roles(r, {'Pa': lanes['P'], 'Pb': lanes['P'], 'Qa': lanes['Q'], 'Qb': lanes['Q']})
        R['Pb'] = R['Pb'] + (('pull',),); R['Qb'] = R['Qb'] + (('pull',),)
        b['roles'] = R
    return s

def pl22pp(): return pp_from('../../../bank/pl22/pull_twice_mmwmmw.flyer', ext=2)
def pl22pp3(): return pp_from('../../../bank/pl22/pull_twice_mmwmmw.flyer', ext=3)
def pl22ppx(): return pp_from('../../../bank/pl22/pull_twice_mmwmmw.flyer', ext=2, dx=(-1, 0, 1))

def pl22ppd():
    s = pl22pp(); s['connect_mode'] = 'dist'; s['dist_K'] = 16; return s
def pl22pp1(): return pp_from('../../../bank/pl22/pull_twice_mmwmmw.flyer', ext=1)
def pl22pp0(): return pp_from('../../../bank/pl22/pull_twice_mmwmmw.flyer', ext=0)

def pp6(w=3, h=3, ext=1, xb=(-5, 4), share=True):
    """symmetric 6-ring (A0 A1 A2 / B2 B1 B0 grid, B_k = A_k rotated 180 deg) with push-then-pull roles."""
    s = ring6(w=w, h=h, ext=ext, xb=xb)
    for n, b in s['bodies'].items():
        R = b['roles']
        R['Pb'] = R['Pb'] + (('pull',),); R['Qb'] = R['Qb'] + (('pull',),)
    s['share'] = share; s['hard'] = True
    from route2 import ALL6
    s['obs_dirs'] = ALL6
    for b in s['bodies'].values(): b['root'] = None
    return s
def pp6b(): return pp6(w=3, h=3, ext=2)
def pp6c(): return pp6(w=4, h=3, ext=1)

def pp6fix(p=5, ext=3, xb=(-6, 5), d2=(1, 1)):
    """symmetric 6-ring, push-then-pull, hand-fixed lanes: every body has a diagonal lane pair at the centre of its
    grid cell (P lane L1, Q lane L1 + d2; B bodies are the 180 deg images, so their P lane is the image of A's)."""
    from route2 import ALL6
    pos = {'A0': (0, 1), 'A1': (1, 1), 'A2': (2, 1), 'B2': (0, 0), 'B1': (1, 0), 'B0': (2, 0)}
    mats = {'A0': 'S', 'A1': 'H', 'A2': 'S', 'B0': 'H', 'B1': 'S', 'B2': 'H'}
    Sy, Sz = 2 * p + 2 + 2 + d2[0] - 1, p + 2 + 2 + d2[1] - 1
    bodies = {}
    for n in ('A0', 'A1', 'A2'):
        gy, gz = pos[n]
        L1 = (0, gy * p + 2, gz * p + 2); L2 = (0, L1[1] + d2[0], L1[2] + d2[1])
        k = int(n[1])
        for nn, (P, Q) in ((n, (L1, L2)), ('B' + n[1], ((0, Sy - L1[1], Sz - L1[2]), (0, Sy - L2[1], Sz - L2[2])))):
            gy2, gz2 = pos[nn]
            y0, z0 = gy2 * p, gz2 * p
            box = (xb, (y0 - ext, y0 + p - 1 + ext), (z0 - ext, z0 + p - 1 + ext))
            R = hopper_roles(k, {'Pa': [P], 'Pb': [P], 'Qa': [Q], 'Qb': [Q]})
            R['Pb'] = R['Pb'] + (('pull',),); R['Qb'] = R['Qb'] + (('pull',),)
            bodies[nn] = dict(word=word(k), mat=mats[nn], box=box, roles=R, root=P)
    s = dict(bodies=bodies, hard=True, obs_dirs=ALL6, sym=[(f'A{k}', f'B{k}', (Sy, Sz)) for k in range(3)])
    return s
def pp6fixd(): s = pp6fix(); s['connect_mode'] = 'dist'; s['dist_K'] = 30; return s
def pp6fixd2(): s = pp6fix(ext=2); s['connect_mode'] = 'dist'; s['dist_K'] = 30; return s
