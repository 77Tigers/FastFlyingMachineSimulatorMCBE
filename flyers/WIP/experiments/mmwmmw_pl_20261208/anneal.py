"""simulated annealing of glue + sources with fixed pistons; cost from tools/spacetime.py (checker errors + loads).
Bodies stay glue-connected and every source sits on own glue (moves that break this are rejected).
python anneal.py LAYOUT START_FLYER TARGET_L ITERS SEEDS [PROCS]
LAYOUT gives the pistons (one candidate per role) and the boxes; START_FLYER the initial glue."""
import sys, pathlib, random, math, pickle, subprocess, time, multiprocessing as mp
ROOT = pathlib.Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools'))
from spacetime import Design, nb
from flyer_to_spacetime import design_from_flyer
import layouts
from route2 import Router2, box_cells, ALL6


def pistons_of(spec):
    spec = dict(spec); spec['off'] = ['connect', 'power', 'carry', 'dest', 'seq', 'unfired', 'drag']
    r = Router2(spec)
    out, req = [], {}
    for a in r.alts:
        out.append(a['p'])
        req.setdefault(a['body'], set()).add(a['c'])
    assert len(out) == len({(a['body'], a['role']) for a in r.alts}), 'one candidate per role expected'
    return out, req


def ncomp(cells):
    """glue components + unsupported sources"""
    gs = {c for c, k in cells.items() if k[0] == 'G'}
    seen, n = set(), 0
    for c0 in gs:
        if c0 in seen: continue
        n += 1; seen.add(c0); st = [c0]
        while st:
            x = st.pop()
            for q in nb(x):
                if q in gs and q not in seen: seen.add(q); st.append(q)
    bad = sum(1 for c, k in cells.items() if k[0] != 'G' and not any(q in gs for q in nb(c)))
    return max(n, 1) - 1 + bad + (0 if gs else 1)


def connected(cells, kinds):
    glue = [c for c, k in cells.items() if k[0] == 'G']
    if not glue: return False
    gs = set(glue); seen = {glue[0]}; st = [glue[0]]
    while st:
        x = st.pop()
        for q in nb(x):
            if q in gs and q not in seen: seen.add(q); st.append(q)
    if len(seen) != len(gs): return False
    for c, k in cells.items():
        if k[0] != 'G' and not any(q in gs for q in nb(c)): return False
    return True


class Anneal:
    def __init__(self, spec, start, target, seed, soft=False):
        self.soft = soft
        self.P, self.req = pistons_of(spec)
        self.B = spec['bodies']
        self.box = {b: set(box_cells(v['box'])) for b, v in self.B.items()}
        self.target = target
        self.rng = random.Random(seed)
        self.state = {b: dict(start.bodies[b].cells) for b in self.B}
        for b in self.B:
            for c in self.req.get(b, ()): self.state[b][c] = ('G',)

    def design(self, st=None):
        st = st or self.state
        d = Design()
        for b, v in self.B.items():
            body = d.body(b, v['word'], v['mat'])
            body.cells = dict(st[b])
        d.pistons = list(self.P)
        return d

    def cost(self, st):
        d = self.design(st)
        errs = d.check(self.P)
        L = d.loads(self.P)
        over, mx = 0, 0
        for k, (own, r, f, _) in L.items():
            tot = own + r + f; mx = max(mx, tot); over += max(0, tot - self.target)
        nc = sum(ncomp(v) for v in st.values()) if self.soft else 0
        return 30 * (len(errs) + nc) + 8 * over + 0.2 * sum(len(v) for v in st.values()), len(errs) + nc, mx

    def propose(self):
        rng = self.rng
        b = rng.choice(list(self.B))
        cells = self.state[b]
        new = dict(cells)
        mv = rng.random()
        if self.soft and rng.random() < 0.15:
            comps = self.comps(cells)
            if len(comps) > 1:
                a = rng.choice(comps)
                if rng.random() < 0.3 and not (a & self.req.get(b, set())):
                    for c in a: del new[c]          # drop a component without contacts
                else:
                    path = self.path(b, cells, a, rng)
                    if path is None: return None
                    for c in path: new[c] = ('G',)
                st = dict(self.state); st[b] = new
                return st
        if mv < 0.35:     # add glue next to the body
            cand = [q for c in cells for q in nb(c) if q in self.box[b] and q not in cells]
            if not cand: return None
            q = rng.choice(cand); new[q] = ('G',)
            if self.soft and rng.random() < 0.5:    # grow a short straight run
                d = (q[0] - 0, q[1], q[2])
                for k in range(rng.randint(1, 3)):
                    src = [c for c in nb(q) if c in cells]
                    if not src: break
                    s0 = src[0]; q2 = tuple(2 * a - b_ for a, b_ in zip(q, s0))
                    if q2 not in self.box[b] or q2 in new: break
                    new[q2] = ('G',); q = q2
        elif mv < 0.65:   # remove a cell
            c = rng.choice(list(cells))
            if c in self.req.get(b, ()): return None
            del new[c]
        elif mv < 0.8:    # move / add a source
            cand = [q for c, k in cells.items() if k[0] == 'G' for q in nb(c) if q in self.box[b] and q not in cells]
            if not cand: return None
            srcs = [c for c, k in cells.items() if k[0] != 'G']
            if srcs and rng.random() < 0.7: del new[rng.choice(srcs)]
            q = rng.choice(cand)
            new[q] = ('R',) if rng.random() < 0.4 else ('O', rng.choice(ALL6))
        elif mv < 0.9:    # turn an observer / swap kind
            srcs = [c for c, k in cells.items() if k[0] != 'G']
            if not srcs: return None
            c = rng.choice(srcs)
            new[c] = ('O', rng.choice(ALL6)) if rng.random() < 0.8 else ('R',)
        else:             # glue <-> source swap
            c = rng.choice(list(cells))
            if c in self.req.get(b, ()): return None
            new[c] = ('G',) if cells[c][0] != 'G' else (('R',) if rng.random() < 0.4 else ('O', rng.choice(ALL6)))
        if not self.soft and not connected(new, None): return None
        st = dict(self.state); st[b] = new
        return st

    def comps(self, cells):
        gs = {c for c, k in cells.items() if k[0] == 'G'}
        seen, out = set(), []
        for c0 in gs:
            if c0 in seen: continue
            comp = {c0}; seen.add(c0); st = [c0]
            while st:
                x = st.pop()
                for q in nb(x):
                    if q in gs and q not in seen: seen.add(q); st.append(q); comp.add(q)
            out.append(comp)
        return out

    def path(self, b, cells, comp, rng):
        """random shortest path of empty box cells from comp to other glue of b"""
        gs = {c for c, k in cells.items() if k[0] == 'G'}
        other = gs - comp
        prev = {c: None for c in comp}
        frontier = list(comp); rng.shuffle(frontier)
        while frontier:
            nxt = []
            for x in frontier:
                nbs = list(nb(x)); rng.shuffle(nbs)
                for q in nbs:
                    if q in prev or q not in self.box[b]: continue
                    if q in other:
                        out, y = [], x
                        while prev[y] is not None: out.append(y); y = prev[y]
                        return out
                    if q in cells: continue
                    prev[q] = x; nxt.append(q)
            frontier = nxt
        return None

    def run(self, iters, T0=6.0, T1=0.3, log=None):
        cur, e, mx = self.cost(self.state)
        best = (cur, e, mx, self.state)
        for i in range(iters):
            T = T0 * (T1 / T0) ** (i / iters)
            st = self.propose()
            if st is None: continue
            c, e2, mx2 = self.cost(st)
            if c <= cur or self.rng.random() < math.exp((cur - c) / T):
                self.state, cur = st, c
                if (e2, mx2, c) < (best[1], best[2], best[0]):
                    best = (c, e2, mx2, st)
                    if log: log(i, c, e2, mx2)
        return best


def work(args):
    layout, flyer, target, iters, seed, soft = args
    spec = getattr(layouts, layout)()
    start = pickle.load(open(flyer, 'rb')) if flyer.endswith('.pkl') else design_from_flyer(flyer, 6)[0]
    a = Anneal(spec, start, target, seed, soft=soft)
    t0 = time.time()
    best = a.run(iters, log=lambda i, c, e, mx: print(f'seed {seed} it {i} cost {c:.1f} errs {e} max {mx} {time.time()-t0:.0f}s', flush=True))
    return seed, best[1], best[2], best[3], a


SOFT = '--soft' in sys.argv
if SOFT: sys.argv.remove('--soft')

if __name__ == '__main__':
    layout, flyer, target, iters, seeds = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5])
    procs = int(sys.argv[6]) if len(sys.argv) > 6 else min(seeds, 15)
    exe = ROOT / 'target' / 'release' / 'fastflyer-research'
    out = pathlib.Path('out'); out.mkdir(exist_ok=True)
    with mp.Pool(procs) as pool:
        for seed, e, mx, st, a in pool.imap_unordered(work, [(layout, flyer, target, iters, s, SOFT) for s in range(seeds)]):
            print(f'DONE seed {seed} errs {e} max {mx}', flush=True)
            pickle.dump(a.design(st), open(out / f'{layout}_sabest{seed}.pkl', 'wb'))
            if e: print('   ', [x[:3] for x in a.design(st).check(a.P)], 'comps', [len(a.comps(st[b])) for b in a.B], flush=True)
            if e == 0:
                d = a.design(st)
                d.report()
                pickle.dump(d, open(out / f'{layout}_sa{seed}_L{mx}.pkl', 'wb'))
                for t0 in range(6):
                    fp = out / f'{layout}_sa{seed}_L{mx}_s{t0}.flyer'; d.to_flyer(t0, limit=mx).save(fp)
                    res = subprocess.run([str(exe), 'measure', str(fp), '600'], capture_output=True, text=True)
                    print('  sim', t0, res.stdout.strip().replace('\n', ' | ')[:200], flush=True)
