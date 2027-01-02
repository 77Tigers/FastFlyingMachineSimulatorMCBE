"""New backs at any speed, drawn from a grammar and not by changing what is there: backs.py EXE OUT MINUTES JOBS --speed 4/13 [--think S] [--per N] [--twice P] [--size LOW HIGH]
A tree: the back (root) is only pulled, every other segment is pushed by the one it hangs on. What a push leaves over are pulls, and those come from segments further on in the same tree: from a child, or a grandchild or a cousin. `--twice`: how often two pulls
come from one and the same segment, a double pull. Two roots may share pullers. The builder's estimate chooses the start times. Of every back (root, its pullers and how they hang together) the PER graphs with the least burden are built, then the lightest ones again with more steps.
OUT/log.jsonl is like one of breed.py."""
import argparse, collections, json, os, random, subprocess, sys, threading, time
from concurrent.futures import ThreadPoolExecutor
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), *4 * ['..']); sys.path.append(os.path.join(ROOT, 'tools')); import graphs, next_step
arg = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); add = arg.add_argument
add('exe'); add('out'); add('minutes', type=float); add('jobs', type=int); add('--speed', required=True); add('--think', type=float, default=60); add('--per', type=int, default=2); add('--twice', type=float, default=.6); add('--size', type=int, nargs=2, default=[8, 14]); add('--steps', type=int, default=8000); add('--seed', type=int, default=1); add('--like', nargs='*', default=[], help='flyers with as many moves, of any speed: their graphs, with some of the pulls made double and some segments at the end left out, instead of drawn ones')
def draw(rng, n, m, twice):
    """{(victim, kind, source): moves}, the back's signature."""
    roots = 1 if rng.random() < .75 else 2; parent = [None] * roots; split = rng.choice([1, 2, 2, 2, 3])
    for v in range(roots, n):
        # Mostly chains, with a few forks near the root.
        kids = collections.Counter(parent); ends = [u for u in range(v) if not kids[u]]; forks = [u for u in range(v) if kids[u] and kids[u] < (split + 1 if parent[u] is None else 2)]
        parent.append(rng.choice(ends) if ends and (not forks or rng.random() < (.8 if v > split + roots else .35)) else rng.choice(forks))
    kids = collections.defaultdict(list); [kids[p].append(v) for v, p in enumerate(parent) if p is not None]; arrows = collections.Counter()
    if any(not kids[r] for r in range(roots)): return None
    for v in range(n):
        near = kids[v] + [g for k in kids[v] for g in kids[k]] * 1
        if parent[v] is None and roots == 2: near += kids[1 - v]
        if parent[v] is not None and rng.random() < .15: near += [k for k in kids[parent[v]] if k != v]
        if not near: pulls = 0
        elif parent[v] is None: pulls = m
        else: pulls = rng.choices(range(m), [2, 5, 4, .6][:m] + [.2] * (m - 4))[0]
        if pulls < m: arrows[v, 'push', parent[v]] = m - pulls
        while pulls:
            s = rng.choices(near, [3 if u in kids[v] else 1 for u in near])[0]; k = 2 if pulls > 1 and rng.random() < twice else 1
            if arrows[v, 'pull', s] + k > 2 and len(near) * 2 >= m: continue
            arrows[v, 'pull', s] += k; pulls -= k
    return dict(arrows)
def alter(rng, arrows, twice):
    """A graph of a known flyer with a few changes: a leaf less, or two single pulls of a segment that now come from one and the same."""
    arrows = dict(arrows)
    for _ in range(rng.choice([0, 1, 1, 2, 3, 5])):
        if rng.random() > twice:
            gives = {s for v, k, s in arrows if k == 'push'}; leaves = [v for v in {v for v, _, _ in arrows} if v not in gives]; gone = rng.choice(leaves or list(gives))
            for (v, k, s), x in list(arrows.items()):
                if gone not in (v, s): continue
                del arrows[v, k, s]
                # What it pulled somebody else has to do: another puller, or the push.
                if s == gone and v != gone:
                    to = [a for a in arrows if a[0] == v]
                    if not to: return None
                    arrows[rng.choice(to)] += x
        else:
            one = collections.defaultdict(list); [one[v].append((v, k, s)) for (v, k, s), x in arrows.items() if k == 'pull' and x == 1]; can = [l for l in one.values() if len(l) > 1]
            # Or one of its pushes becomes a second pull.
            more = [(a, b) for a in arrows if a[1] == 'pull' and arrows[a] == 1 for b in arrows if b[0] == a[0] and b[1] == 'push' and arrows[b] > 1]
            if can and (not more or rng.random() < .5): a, b = rng.sample(rng.choice(can), 2); arrows[a] = 2; del arrows[b]
            elif more: a, b = rng.choice(more); arrows[a] = 2; arrows[b] -= 1
    names = {v: i for i, v in enumerate(sorted({s for a in arrows for s in (a[0], a[2])}))}
    return {(names[v], k, names[s]): x for (v, k, s), x in arrows.items()}
def back(arrows):
    """What hangs together around the roots: the roots, who pulls them, and all arrows among those, the same for graphs whose segments have other numbers."""
    pushed = {v for v, k, _ in arrows if k == 'push'}; roots = {s for a in arrows for s in (a[0], a[2])} - pushed
    core = roots | {s for v, k, s in arrows if v in roots}; some = {a: n for a, n in arrows.items() if a[0] in core and a[2] in core}
    name = {v: str(v in roots) for v in core}
    for _ in range(4): name = {v: str(hash((name[v],) + tuple(sorted((k, n, name[s], 0) for (w, k, s), n in some.items() if w == v) + sorted((k, n, name[w], 1) for (w, k, s), n in some.items() if s == v)))) for v in core}
    say = lambda s: ''.join(f'{n}' for n in sorted((n for (v, k, _), n in arrows.items() if v == s and k == 'pull'), reverse=True))
    return len(roots), len(core), ' '.join(sorted(say(r) for r in roots)), hash(tuple(sorted(name.values()))) % 10 ** 6
here = threading.local()
def timed(exe, arrows, n, m, c):
    """The graph with the start times that the estimate chooses, and its burden."""
    if not hasattr(here, 'p'): here.p = subprocess.Popen([exe, 'estimate', '--many'], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, bufsize=1)
    here.p.stdin.write('\n'.join([f'graph {n} {m} {c}', *(f'arrow {v} {k} {s} {x}' for (v, k, s), x in arrows.items()), 'end']) + '\n'); here.p.stdin.flush(); said = json.loads(here.p.stdout.readline() or 'null')
    return (said['burden'], said['timing']['text']) if said and isinstance(said['timing'], dict) and 'text' in said['timing'] else None
def main():
    a = arg.parse_args(); a.exe = os.path.abspath(a.exe); m, c = map(int, a.speed.split('/')); rng = random.Random(a.seed); os.makedirs(a.out + '/flyers', exist_ok=True); began = time.time(); end = began + 60 * a.minutes; found = collections.defaultdict(list); tried = collections.Counter()
    known = [g[1] for g in (graphs.look(a.exe, f)[0] for f in a.like) if sum(x for (v, _, _), x in g[1].items() if v == g[1].__iter__().__next__()[0]) == m]
    def think(seed):
        rng = random.Random(seed)
        while time.time() < began + a.think:
            n = rng.randint(*a.size); arrows = alter(rng, rng.choice(known), a.twice) if known else draw(rng, n, m, a.twice)
            if not arrows: continue
            n = len({s for g in arrows for s in (g[0], g[2])})
            if known and not a.size[0] <= n <= a.size[1]: continue
            said = timed(a.exe, arrows, n, m, c); tried[said is not None] += 1
            if said: found[back(arrows)].append((said[0], said[1]))
    if a.like: print(len(known), 'known graphs', flush=True)
    with ThreadPoolExecutor(a.jobs) as pool: list(pool.map(think, [f'{a.seed} {i}' for i in range(a.jobs)]))
    jobs = sorted((b, text, way) for way, all_ in found.items() for b, text in sorted(set(all_))[:a.per]); print(f'{sum(tried.values())} drawn, {tried[True]} with a timing, {len(found)} backs, {len(jobs)} graphs to build, burden {jobs[0][0]:.1f} to {jobs[-1][0]:.1f}', flush=True)
    log = open(a.out + '/log.jsonl', 'a'); best = {}
    def one(job, steps):
        b, text, way = job
        if time.time() > end: return
        seed = rng.randrange(10 ** 6); path = f'{a.out}/flyers/{seed}_{abs(hash(text)) % 10 ** 6}'; t = time.time()
        try: loads = graphs.build(a.exe, graphs.parse(text), steps, seed, path, builders=1, seconds=min(240, max(1, end - t)))
        except Exception: return
        if not loads: return
        level = next_step.level(loads); log.write(json.dumps(dict(name='backs', moves=m, cycle=c, size=len(loads), seed=seed, steps=steps, loads=loads, seconds=round(time.time() - t, 2), way=way, burden=b, text=text, flyer=os.path.basename(path) + '.flyer')) + '\n'); log.flush()
        if level < best.get(job, 99): best[job] = level
        if level <= min(best.values()): print(f'{(time.time() - began) / 60:.1f} min {level:.2f}, {len(loads)} segments, burden {b:.1f}, {steps} steps, back {way}: {" ".join(map(str, loads))} {os.path.basename(path)}', flush=True)
    with ThreadPoolExecutor(a.jobs) as pool:
        some = max(1, int(a.steps))
        list(pool.map(lambda j: one(j, some), jobs))
        while time.time() < end and best:
            # The lightest of each back, so that one back does not get all the time.
            some *= 3; seen = set(); next_ = [j for j in sorted(best, key=best.get) if j[2] not in seen and not seen.add(j[2])][:max(4, len(best) // (some // a.steps * 2))]; list(pool.map(lambda j: one(j, some), next_ * 2))
    print(len(best), 'built; lightest per back:'); seen = set()
    for j in sorted(best, key=best.get):
        if j[2] not in seen and not seen.add(j[2]) and len(seen) < 16: print(f'  {best[j]:.2f} burden {j[0]:.1f} back {j[2]}')
if __name__ == '__main__': main()
