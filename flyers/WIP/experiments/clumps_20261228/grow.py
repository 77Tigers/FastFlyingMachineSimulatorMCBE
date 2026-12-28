"""Grows a flyer from the back: grow.py EXE OUT MINUTES JOBS [--speed 4/12] [--strands 2] [--later 6] [--long 8] [--far 4] [--most 6] [--keep 14] [--tries 14] [--steps 4000] [--goal 13].
STRANDS equal ladders, each LATER ticks after the one before. The first segments of each are built, and what pulls them from further ahead is moved from outside (`given`), so it is not yet a flyer. In every round one more segment per ladder gets movers of its own: the one behind it
pushes it at least once, and any segment at most FAR ahead of it may pull it. New builds go on from the blocks of the shorter ones. When LONG segments are there nothing comes from outside any more: a flyer. Kept are the lightest, separately for each number of moves that still come from outside: a back
that lets others do more is lighter, but has to pay for it later. Every build is a line in OUT/log.jsonl."""
import argparse, collections, itertools, json, os, random, subprocess, sys, time; from concurrent.futures import ThreadPoolExecutor
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), *4 * ['..']); sys.path.append(os.path.join(ROOT, 'tools')); import graphs, next_step
class Bundle:
    def __init__(self, space, k, d, long, far, most):
        self.space, self.k, self.d, self.long, self.far, self.most = space, k, d, long, far, most; n, c = space.m, space.cycle; self.first = '10' * n + '0' * (c - 2 * n)
    def number(self, b, i):
        by = (b * self.d - 4 * i) % self.space.cycle; return self.space.number[self.first[-by:] + self.first[:-by] if by else self.first]
    def ways(self, i):
        """All movers for segment i of a ladder: (kind, how many ladders further, segment) per move."""
        v = self.number(0, i); slots = [[('pull', b, j) for b in range(self.k) for j in range(max(0, i - 1), min(self.long, i + self.far + 1)) if (b, j) != (0, i) and t in self.space.by['pull'][self.number(b, j), v]] + ([('push', 0, i - 1)] if i and t in self.space.by['push'][self.number(0, i - 1), v] else []) for t in self.space.moves(v)]
        return [w for w in itertools.product(*slots) if (not i or ('push', 0, i - 1) in w) and len({x for x in w if x[0] == 'pull'}) == sum(x[0] == 'pull' for x in w)]
    def gives(self, picks):
        got = collections.Counter(j for w in picks for _, _, j in w)
        return got
    def fine(self, picks):
        g = self.gives(picks); return all(n + (j >= len(picks) - 1 and j + 1 < self.long) <= self.most for j, n in g.items())
    def outside(self, picks):
        return sum(n for j, n in self.gives(picks).items() if j >= len(picks))
    def partners(self, picks):
        near = collections.defaultdict(set)
        for i, w in enumerate(picks):
            for _, b, j in w: near[i].add((b, j)); near[j].add((-b % self.k, i))
        return sum(len(p) ** 2 for p in near.values())
    def graph(self, picks):
        k, core = self.k, len(picks); names = [(b, i) for i in range(core) for b in range(k)]; names += sorted({((b + s) % k, j) for s in range(k) for w in picks for _, b, j in w if j >= core}, key=lambda x: x[::-1]); at = {x: a for a, x in enumerate(names)}
        arrows = collections.Counter((at[s, i], kind, at[(s + b) % k, j]) for s in range(k) for i, w in enumerate(picks) for kind, b, j in w); return ([self.space.words[self.number(*x)] for x in names], dict(arrows)), k * core
def main():
    arg = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); add = arg.add_argument; add('exe'); add('out'); add('minutes', type=float); add('jobs', type=int); add('--speed', default='4/12')
    for name, usual in dict(strands=2, later=6, long=8, far=4, most=6, keep=14, tries=14, steps=4000, goal=13, seed=1).items(): add('--' + name, type=int, default=usual)
    a = arg.parse_args(); m, c = map(int, a.speed.split('/')); exe = os.path.abspath(a.exe); os.makedirs(a.out, exist_ok=True); log = open(a.out + '/log.jsonl', 'a'); rng = random.Random(a.seed); began = time.time(); end = began + 60 * a.minutes
    bundle = Bundle(graphs.Space(exe, m, c), a.strands, a.later, a.long, a.far, a.most); known = {(): (0, [], None)}; ident = itertools.count()
    def build(job):
        picks, old, steps = job
        if time.time() > end: return
        g, core = bundle.graph(picks); path = f'{a.out}/{len(picks)}_{next(ident)}'; done = len(g[0]) == core; to = path + ('.flyer' if done else '.txt'); t = time.time(); seed = rng.randrange(10 ** 6)
        open(path + '.t', 'w').write(graphs.text(g) + ''.join(f'given {j}\n' for j in range(core, len(g[0]))))
        try: said = subprocess.run([exe, 'build', '--timing', path + '.t', '--steps', str(steps), '--seed', str(seed), '--builders', '1', '-o', to, *(['--from', old] if old else [])], capture_output=True, text=True, timeout=max(1, min(60, end - t))).stdout
        except subprocess.TimeoutExpired: return
        finally: os.remove(path + '.t')
        loads = graphs.loads_in(said)
        if not loads or any(l.startswith('   ') and 'is hit 0' not in l for l in said.splitlines()): return os.path.exists(to) and os.remove(to)
        own = loads[:core:a.strands]; log.write(json.dumps(dict(name='grow' if done else None, moves=m, cycle=c, size=len(loads), loads=loads, core=core, steps=steps, seed=seed, seconds=round(time.time() - t, 1), graph=str(picks), text=graphs.text(g), flyer=os.path.basename(to))) + '\n'); log.flush()
        return next_step.level(loads[:core]), loads[:core], to, picks
    for size in range(1, a.long + 1):
        jobs = []; seen = set(); ways = bundle.ways(size - 1)
        for picks, (_, _, old) in known.items():
            new = [p for w in ways if bundle.fine(p := (*picks, w))]; new.sort(key=lambda p: (bundle.partners(p), rng.random())); sorts = collections.defaultdict(list); [sorts[bundle.outside(p)].append(p) for p in new]
            row = [p for some in itertools.zip_longest(*sorts.values()) for p in some if p][:a.tries if picks else 80]; jobs += [(p, from_, a.steps) for p in row for from_ in dict.fromkeys((old, None))]
        with ThreadPoolExecutor(a.jobs) as pool: got = [r for r in pool.map(build, jobs) if r]
        found = {}
        for level, loads, to, picks in got:
            if level < found.get(picks, (99,))[0]: found[picks] = level, loads, to
        # The best few get more steps, then the lightest per number of moves from outside go on.
        def best(n):
            sorts = collections.defaultdict(list); [sorts[bundle.outside(p)].append(p) for p in sorted(found, key=lambda p: found[p][0])]
            return [p for some in itertools.zip_longest(*sorts.values()) for p in some if p][:n]
        with ThreadPoolExecutor(a.jobs) as pool: more = [r for r in pool.map(build, [(p, found[p][2], 4 * a.steps) for p in best(2 * a.keep)]) if r]
        for level, loads, to, picks in more:
            if level < found[picks][0]: found[picks] = level, loads, to
        known = {p: found[p] for p in best(a.keep)}; keep = {v[2] for v in found.values() if v in known.values()}; [os.remove(r[2]) for r in got + more if r[2] not in keep and os.path.exists(r[2])]
        print(f'{(time.time() - began) / 60:.1f} min, {size} per ladder, {len(jobs)} builds, {len(found)} backs; lightest per moves from outside:', *(f'{o}: {min(v[0] for p, v in found.items() if bundle.outside(p) == o):.2f}' for o in sorted({bundle.outside(p) for p in found})), flush=True)
        if not known or time.time() > end: break
    for p, v in sorted(known.items(), key=lambda x: x[1][0])[:6]: print(f'{v[0]:.2f}', v[1][::a.strands], v[2], ' '.join(f"{i}:" + ' '.join(f"{'>' if k == 'push' else '<'}{b}.{j}" for k, b, j in w) for i, w in enumerate(p)))
if __name__ == '__main__': main()
