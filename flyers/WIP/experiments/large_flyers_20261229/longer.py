"""Why do longer chains in front help? longer.py EXE FLYER STEPS SEEDS JOBS CHANGES: the graph of FLYER with every chain end CHANGES (-2,0,2,6) segments longer or shorter, each built from nothing twice: `same`: the same number of steps in all, `more`: steps in proportion to the segments, as our searches do. With a last argument `most`: all lengths get the steps of the longest one, from seed 100 on. Per kind the level of the whole flyer and of the segments that all lengths have. Lines go to out/longer/log.jsonl."""
import concurrent.futures, json, os, subprocess, sys
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), *4 * ['..']); sys.path.append(os.path.join(ROOT, 'tools'))
import graphs, next_step
exe, flyer, (steps, seeds, jobs) = os.path.abspath(sys.argv[1]), sys.argv[2], map(int, sys.argv[3:6]); changes = [int(c) for c in sys.argv[6].split(',')]
out = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'out', 'longer'); os.makedirs(out, exist_ok=True)
(words, arrows), loads = graphs.look(exe, flyer); space = graphs.Space(exe, words[0].count('1'), len(words[0])); inner = space.inner((words, arrows))


def longer(inner):
    """Every end pushes a new one, in the time of the next step of a ladder, that pulls it once."""
    words, made = list(inner[0]), dict(inner[1]); pushers = {s for k, s in made.values() if k == 'push'}; done = 0
    for v in [v for v in range(len(inner[0])) if v not in pushers]:
        par = next((s for (x, _), (k, s) in made.items() if x == v and k == 'push'), None)
        if par is None: continue
        for w in sorted(range(len(space.words)), key=lambda w: -len(space.by['push'][words[v], w])):
            pull = [t for t in space.by['pull'][w, words[v]] if made[v, t] == ('push', par)]
            if len(space.by['push'][words[v], w]) == space.m and pull:
                made[v, min(pull)] = 'pull', len(words); made.update({(len(words), t): ('push', v) for t in space.moves(w)}); words.append(w); done += 1; break
    return (words, made) if done else None


def shorter(inner):
    """Every end goes that nobody but the one behind it needs."""
    words, made = inner; pushers = {s for k, s in made.values() if k == 'push'}; gone = set(); made = dict(made)
    for v in [v for v in range(len(words)) if v not in pushers]:
        par = next((s for (x, _), (k, s) in made.items() if x == v and k == 'push'), None); new = {}
        helps = [(x, t) for (x, t), (k, s) in made.items() if s == v]
        for x, t in helps:
            by = next((s for (y, _), (k, s) in made.items() if y == x and k == 'push'), None)
            if by is None or by in gone or t not in space.by['push'][words[by], words[x]]: break
            new[x, t] = 'push', by
        else:
            if par is not None and all(x == par for x, _ in helps): made.update(new); gone.add(v)
    keep = [v for v in range(len(words)) if v not in gone]; at = {v: i for i, v in enumerate(keep)}
    return ([words[v] for v in keep], {(at[v], t): (k, at[s]) for (v, t), (k, s) in made.items() if v in at}) if gone else None


def one(job):
    c, how, seed = job; graph = kinds[c]; n = len(graph[0]); path = f'{out}/{os.path.basename(flyer)[:-6]}_{c}_{how}_{seed}'
    with open(path + '.t', 'w') as f: f.write(graphs.text(graph))
    all = steps * dict(same=len(words), more=n, most=max(len(g[0]) for g in kinds.values()))[how] // 10
    said = subprocess.run([exe, 'build', '--timing', path + '.t', '--steps', str(all), '--seed', str(seed), '--builders', '1', '-o', path + '.flyer'], capture_output=True, text=True).stdout
    return dict(flyer=os.path.basename(flyer), change=c, how=how, seed=seed, size=n, all=all, steps=steps, loads=graphs.loads_in(said) if '(0 problems)' in said else None, text=graphs.text(graph))


kinds = {}
for c in changes:
    now = inner
    for _ in range(abs(c)): now = now and (longer if c > 0 else shorter)(now)
    if now and space.inner(space.graph(now)): kinds[c] = space.graph(now)
    else: print('impossible:', c)
print(os.path.basename(flyer), 'exists:', round(next_step.level(loads), 2), '| segments:', {c: len(g[0]) for c, g in kinds.items()}, flush=True)
level = lambda l: next_step.level(l)
with concurrent.futures.ThreadPoolExecutor(jobs) as pool, open(f'{out}/log.jsonl', 'a') as f:
    rows = []
    for r in pool.map(one, [(c, 'most', 100 + s) for s in range(seeds) for c in kinds] if 'most' in sys.argv else [(c, h, s) for s in range(seeds) for c in kinds for h in ('same', 'more') if c or h == 'more']): rows.append(r); f.write(json.dumps(r) + '\n'); f.flush()
for c in kinds:
    for h in ('same', 'more', 'most'):
        some = [r['loads'] for r in rows if r['change'] == c and r['loads'] and r['how'] == h]
        if some: y = sorted(map(level, some)); print(f'{len(some[0]):3} segments, {h} steps: middle {y[len(y) // 2]:.2f} lightest {y[0]:.2f} | {sum(max(l) <= max(loads) + 1 for l in some)} of {len(y)} at most 1 PL above the flyer that exists')
