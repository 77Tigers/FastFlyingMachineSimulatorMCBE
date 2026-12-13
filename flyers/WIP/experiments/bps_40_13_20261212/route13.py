"""Route ring13 (26-body 13-tick push-then-pull ring) with tools/spacetime_route.py.  Every run < 5 s.
  python route13.py cand NA PAT I        candidates of body I (0..12) in a local 5-body design -> work/c_NA_PAT_I.pkl
  python route13.py route NA PAT [CAP]   tie halves (rot180), route all -> work/r_NA_PAT.pkl
  python route13.py fly PKL [LIMIT]      export every start tick 0..12 (mid-move states) and measure in the sim
PAT = 13 link offsets of one half (sum 8).  env NEAR (yz radius, 2), XR (x margin, 3), LAZY=1, FIRST=1, MAXLOAD."""
import sys, os, time, pickle, pathlib, subprocess, collections
import ring13
from ring13 import ROOT
from spacetime_route import route, _key
from ticktime import nb
T0 = time.time()
W = pathlib.Path('work'); W.mkdir(exist_ok=True)
nm = lambda i: f'X{i % 26}'

def full(NA, pat):
    g, cen = ring13.geometry(NA); pat = [int(c) for c in (pat.split(',') if ',' in pat else pat)]
    return ring13.build(g, pat + pat), g, cen

def local(NA, pat, i):
    g, cen = ring13.geometry(NA); pat = [int(c) for c in (pat.split(',') if ',' in pat else pat)]
    d = ring13.build(g, pat + pat)
    keep = {nm(i + k) for k in range(-2, 3)}
    for b in list(d.bodies):
        if b not in keep | {nm(i - 3)}: del d.bodies[b]          # i-3 stays for its observers (they fire i-2)
    d.pistons = [p for p in d.pistons if p.victim in keep]
    return d, g

def cands(NA, pat, i):
    d, g = local(NA, pat, i)
    base = d.check(); basekeys = {_key(e) for e in base}
    hard = [e for e in base if e[0] != 'no_carrier']
    assert not hard, hard[:4]
    need = {(e[2], e[1]) for e in base if e[0] == 'no_carrier'}
    b = nm(i); body = d.bodies[b]
    NEAR = int(os.environ.get('NEAR', 2)); XR = int(os.environ.get('XR', 3))
    keys = [c[1:] for c in body.cells]
    for j in (i - 1, i + 1):
        keys += [g[j % 26][0], g[j % 26][1]]
    xs = [c[0] for c in body.cells]
    out = {}
    for x in range(min(xs) - XR, max(xs) + XR + 1):
        for y in range(min(k[0] for k in keys) - NEAR, max(k[0] for k in keys) + NEAR + 1):
            for z in range(min(k[1] for k in keys) - NEAR, max(k[1] for k in keys) + NEAR + 1):
                if min(max(abs(y - k[0]), abs(z - k[1])) for k in keys) > NEAR: continue
                p = (x, y, z)
                if p in body.cells: continue
                body.cells[p] = ('G',); e = d.check(); del body.cells[p]
                if any(_key(q) not in basekeys for q in e): continue
                out[(b, p)] = need - {(q[2], q[1]) for q in e if q[0] == 'no_carrier'}
    return out

if __name__ == '__main__':
    cmd = sys.argv[1]
    if cmd == 'cand':
        NA, pat, i = int(sys.argv[2]), sys.argv[3], int(sys.argv[4])
        c = cands(NA, pat, i)
        pickle.dump(c, open(W / f'c_{NA}_{pat}_{os.environ.get("CORNERS", "")}_{i}.pkl', 'wb'))
        useful = sum(1 for v in c.values() if v)
        print(f'body {i}: {len(c)} candidates, {useful} carry something, needs covered',
              len(set().union(*c.values())) if c else 0, f'{time.time() - T0:.1f}s')
    elif cmd == 'route':
        NA, pat = int(sys.argv[2]), sys.argv[3]; cap = int(sys.argv[4]) if len(sys.argv) > 4 else 40
        d, g, cen = full(NA, pat)
        im = lambda c: (c[0], cen[0] - c[1], cen[1] - c[2])
        def pm(n):   # piston name X{i}{run}{kind}
            k = n[1:].rstrip('abps'); return nm(int(k) + 13) + n[1 + len(k):]
        cand = {}
        for i in range(13):
            for (b, c), v in pickle.load(open(W / f'c_{NA}_{pat}_{os.environ.get("CORNERS", "")}_{i}.pkl', 'rb')).items():
                cand[(b, c)] = v; cand[(nm(i + 13), im(c))] = {(pm(n), t) for n, t in v}
        # rot180 halves; with TRANS=1 also the interior bodies of each side as translations of each other
        inter = [i for i in range(1, 12) if i not in (NA - 1, NA) and i + 1 not in (NA - 1, NA, 12)]
        def tie(b, c):
            i = int(b[1:]); out = [(nm(i + 13), im(c))]
            if os.environ.get('TRANS') and i % 13 in inter:
                j = i % 13; st = (2, 1) if j < NA else (-1, 2); dx = d.x0[j + 1] - d.x0[j]
                out.append((nm(i + 1), (c[0] + dx, c[1] + (st[0] if i < 13 else -st[0]), c[2] + (st[1] if i < 13 else -st[1]))))
            return out
        ML = int(os.environ.get('MAXLOAD', 0)) or None
        R = int(os.environ.get('R', 2))
        hint = None
        if os.environ.get('PHASE', '1') == '1':
            # phase 1: carriers only (no connectivity), useful candidates only -> work/h_*.pkl
            useful = {k: v for k, v in cand.items() if v}
            if os.environ.get('OWNR'):    # carriers within this yz distance of the body's own fixed cells only
                orr = int(os.environ['OWNR'])
                free = {NA - 1, NA, 12, 0}                                 # bodies at the corners keep every carrier
                useful = {(b, c): v for (b, c), v in useful.items() if int(b[1:]) % 13 in free
                          or min(abs(c[1] - q[1]) + abs(c[2] - q[2]) for q in d.bodies[b].cells) <= orr}
            sol = route(d, {}, budget=max(0.5, 4.6 - (time.time() - T0)), cand=useful, tie=tie, conn=False, verbose=True, maxload=ML)
            if not sol: sys.exit()
            pickle.dump(sol, open(W / f'h_{NA}_{pat}_{os.environ.get("CORNERS", "")}.pkl', 'wb')); print('phase 1 saved', {b: len(v) for b, v in list(sol.items())[:13]}); sys.exit()
        sol1 = pickle.load(open(W / f'h_{NA}_{pat}_{os.environ.get("CORNERS", "")}.pkl', 'rb'))
        man = lambda a, b: sum(abs(x - y) for x, y in zip(a, b))
        sub = {(b, c): v for (b, c), v in cand.items() if min(man(c, q) for q in list(sol1[b]) + list(d.bodies[b].cells)) <= R}
        if os.environ.get('KEEPCAR'): sub.update({k: v for k, v in cand.items() if v})   # every carrier candidate stays
        print('phase 2 candidates', len(sub), flush=True)
        if os.environ.get('PHASE') == '3':
            # one body type per short run; earlier types are forced (work/s_*.pkl)
            def group(r):
                i = int(r[1:]); g = {i}
                if os.environ.get('TRANS'):
                    while i in inter: i += 1; g.add(i)
                return {nm(j) for j in g} | {nm(j + 13) for j in g}
            sf = W / f's_{NA}_{pat}_{os.environ.get("CORNERS", "")}.pkl'
            st = pickle.load(open(sf, 'rb')) if sf.exists() and not os.environ.get('RESET') else {'done': [], 'sol': {}}
            old = {}
            if os.environ.get('UNDO'):
                for r in os.environ['UNDO'].split(','):
                    st['done'].remove(r)
                    for b in group(r): old[b] = st['sol'].pop(b, set())
            for b, cs in old.items():     # an undone body may always take its old cells back (they were found at any radius)
                for c in cs: sub.setdefault((b, c), cand.get((b, c), set()))
            if old: sol1 = {**sol1, **{b: set(cs) for b, cs in old.items()}}
            cur = os.environ['TYPE'].split(',')
            doneb = set().union(*[group(r) for r in st['done']]) if st['done'] else set()
            sub = {(b, c): v for (b, c), v in sub.items() if b not in doneb or c in st['sol'].get(b, ())}
            for b in doneb:
                for c in st['sol'].get(b, ()): sub[(b, c)] = cand.get((b, c), set())
            force = [(b, c) for b in doneb for c in st['sol'].get(b, ())]
            if os.environ.get('CAP'):     # load cap for the bodies routed in this run (cells + riders, every move tick)
                ML = {b: int(os.environ['CAP']) for r in cur for b in group(r)}
            sol = route(d, {}, budget=max(0.5, 4.6 - (time.time() - T0)), cand=sub, tie=tie, caps={b: cap for b in d.bodies},
                        conn=st['done'] + cur, first=bool(os.environ.get('FIRST')), maxload=ML, verbose=True, hint=sol1, force=force)
            if sol:
                st['done'] = st['done'] + cur; keep = doneb | set().union(*[group(r) for r in cur])
                st['sol'] = {b: v for b, v in sol.items() if b in keep}
                pickle.dump(st, open(sf, 'wb')); print('state', st['done'], {b: len(st['sol'][b]) for b in sorted(keep) if int(b[1:]) < 13})
            sys.exit()
        sol = route(d, {}, budget=max(0.5, 4.6 - (time.time() - T0)), cand=sub, tie=tie, caps={b: cap for b in d.bodies},
                    conn=os.environ['CONNB'].split(',') if os.environ.get('CONNB') else ('lazy' if os.environ.get('LAZY') else True), first=bool(os.environ.get('FIRST')), maxload=ML, verbose=True, hint=sol1)
        if sol:
            print({b: len(B.cells) for b, B in list(d.bodies.items())[:13]}, collections.Counter(x[0] for x in d.check()))
            d.report(); pickle.dump(d, open(W / f'r_{NA}_{pat}_{os.environ.get("CORNERS", "")}.pkl', 'wb'))
    elif cmd == 'fly':
        d = pickle.load(open(sys.argv[2], 'rb')); lim = int(sys.argv[3]) if len(sys.argv) > 3 else 40
        exe = ROOT / 'target' / 'release' / 'fastflyer-research'
        for gt in range(13):
            fp = W / f'{pathlib.Path(sys.argv[2]).stem}_L{lim}_g{gt}.flyer'; d.to_flyer(gt, limit=lim).save(fp)
            r = subprocess.run([str(exe), 'measure', str(fp), '650'], capture_output=True, text=True)
            print('g', gt, ' '.join(w for w in r.stdout.split() if w.startswith(('distance', 'extension_failures'))), r.stderr[:150], flush=True)
