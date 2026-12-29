"""Is the back of a large flyer lighter when the chains in front come later? stages.py EXE FLYER CORE STEPS SEEDS JOBS: cuts the graph of FLYER down to CORE segments (ends go, the deepest first; what they pulled is pushed instead), then with the same number of steps per seed: A everything from nothing, B first the core (60% of the steps), then the whole graph from its blocks. Lines go to out/stages/log.jsonl."""
import concurrent.futures, json, os, sys, time
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), *4 * ['..']); sys.path.append(os.path.join(ROOT, 'tools'))
import graphs, next_step
exe, flyer, core, steps, seeds, jobs = os.path.abspath(sys.argv[1]), sys.argv[2], *map(int, sys.argv[3:7])
out = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'out', 'stages'); os.makedirs(out, exist_ok=True)
(words, arrows), loads = graphs.look(exe, flyer); n = len(words); space = graphs.Space(exe, words[0].count('1'), len(words[0]))


def cut(size):
    """(graph, which segments of the whole one it has)"""
    made = space.inner((words, arrows))[1]; num = [space.number[w] for w in words]; left = set(range(n))
    par = {v: s for (v, _), (k, s) in made.items() if k == 'push'}
    def deep(v, seen=()): return 0 if v not in par or v in seen else 1 + deep(par[v], (*seen, v))
    stuck = set()
    while len(left) > size:
        ends = [v for v in left - stuck if not any(k == 'push' and s == v for (x, _), (k, s) in made.items() if x in left) and v in par]
        if not ends: break
        v = max(ends, key=deep); new = {}
        for (x, t), (k, s) in made.items():
            if x in left and x != v and s == v:
                if x in par and t in space.by['push'][num[par[x]], num[x]]: new[x, t] = 'push', par[x]
                else: new = None; break
        if new is None: stuck.add(v); continue
        made.update(new); left.discard(v)
    keep = sorted(left); at = {v: i for i, v in enumerate(keep)}; some = {}
    for (x, _), (k, s) in made.items():
        if x in left: some[at[x], k, at[s]] = some.get((at[x], k, at[s]), 0) + 1
    return ([words[v] for v in keep], some), keep


small, keep = cut(core)
print(f'{n} segments, {next_step.level(loads):.2f}; the core has {len(keep)}: {keep}', flush=True)
def one(job):
    how, seed = job; path = f'{out}/{os.path.basename(flyer)[:-6]}_{how}_{seed}'; began = time.time(); first = None
    total = steps * n // 10  # what graphs.build makes of `steps`
    if how == 'A': l = graphs.build(exe, (words, arrows), steps, seed, path, builders=1)
    else:
        first = graphs.build(exe, small, int(.6 * total) * 10 // len(keep), seed, path + 'core', builders=1)
        l = first and graphs.build(exe, (words, arrows), int(.4 * total) * 10 // n, seed, path, builders=1, old=path + 'core.flyer')
    return dict(how=how, seed=seed, loads=l, core=first, steps=steps, seconds=round(time.time() - began, 1), keep=keep, text=graphs.text((words, arrows)))
with concurrent.futures.ThreadPoolExecutor(jobs) as pool, open(f'{out}/log.jsonl', 'a') as f:
    rows = []
    for r in pool.map(one, [(h, s) for s in range(seeds) for h in 'AB']): rows.append(r); f.write(json.dumps(r) + '\n'); f.flush()
level = lambda l: round(next_step.level(l), 2)
for how in 'AB':
    some = [r for r in rows if r['how'] == how and r['loads']]; y = sorted(level(r['loads']) for r in some)
    print(how, 'whole:', y, 'middle', y[len(y) // 2] if y else None, '| failed', sum(r['how'] == how for r in rows) - len(y), '| seconds', round(sum(r['seconds'] for r in some) / max(1, len(some))))
    print('   the segments of the core in it:', sorted(level([r['loads'][v] for v in keep]) for r in some))
print('B core alone:', sorted(level(r['core']) for r in rows if r['core']))
