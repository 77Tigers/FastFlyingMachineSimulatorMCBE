"""Growing a large flyer like a crystal: crystal.py EXE FLYER FIRST ADD STEPS SEEDS JOBS. First only the FIRST segments closest to the back, with the segments that move them or that they move already there but moved from outside (`given`, so nothing has to carry or move those); then ADD more at a time become real, each time going on from the blocks. Compared with building everything at once (A) with the same steps in all; every stage gets steps by its number of segments, the last one a third of all. Lines go to out/crystal/log.jsonl.
Unlike in stages.py nobody has to make the moves of a segment that is not there yet."""
import concurrent.futures, json, os, subprocess, sys, time
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), *4 * ['..']); sys.path.append(os.path.join(ROOT, 'tools'))
import graphs, next_step
exe, flyer, (first, add, steps, seeds, jobs) = os.path.abspath(sys.argv[1]), sys.argv[2], map(int, sys.argv[3:8])
out = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'out', 'crystal'); os.makedirs(out, exist_ok=True)
(words, arrows), loads = graphs.look(exe, flyer); n = len(words); total = steps * n // 10
par = {v: s for v, k, s in arrows if k == 'push'}
def deep(v): return 0 if v not in par else 1 + deep(par[v])
order = sorted(range(n), key=lambda v: (deep(v), v))


def piece(real):
    """(graph text, its segments in the numbers of the whole): the real ones, and who moves them as given."""
    real = set(real); some = {a: k for a, k in arrows.items() if a[0] in real}
    names = [v for v in order if v in real]; names += [v for v in order if v not in real and any(s == v for _, _, s in some)]; at = {v: i for i, v in enumerate(names)}
    text = ''.join(f'word {words[v]}\n' for v in names) + ''.join(f'arrow {at[v]} {k} {at[s]} {m}\n' for (v, k, s), m in sorted(some.items())) + ''.join(f'given {at[v]}\n' for v in names if v not in real)
    return text, names


def run(text, all, seed, path, old=None):
    with open(path + '.t', 'w') as f: f.write(text)
    end = '.txt' if 'given' in text else '.flyer'
    said = subprocess.run([exe, 'build', '--timing', path + '.t', '--steps', str(all), '--seed', str(seed), '--builders', '1', '-o', path + end, *(['--from', old] if old else [])], capture_output=True, text=True).stdout
    return (graphs.loads_in(said), path + end) if 'given' in text or '(0 problems)' in said else (None, None)


stages = [*range(first, n, add), n]
def one(job):
    how, seed = job; began = time.time(); path = f'{out}/{how}_{first}_{add}_{seed}'; way = []
    if how == 'A': l, _ = run(graphs.text((words, arrows)), total, seed, path); names = list(range(n))
    else:
        share = [2 * total / 3 * k / sum(stages[:-1]) for k in stages[:-1]] + [total / 3]; old = None
        for i, k in enumerate(stages):
            text, names = piece(order[:k]); l, new = run(text, max(1, int(share[i])), seed // 2 * 8 + 2 + seed % 2, f'{path}_{k}', old)  # as in backfor.py: no equal steps
            if not l: way.append(None); break
            old = new; way.append(round(next_step.level([x for x, v in zip(l, names) if v in order[:k]]), 2))
    return dict(how=how, seed=seed, loads=l and [l[names.index(v)] for v in range(n)] if len(names) == n else None, way=way, steps=steps, first=first, add=add, seconds=round(time.time() - began, 1))


if __name__ == '__main__':
    print(n, 'segments', round(next_step.level(loads), 2), 'stages', stages, 'total steps', total, flush=True)
    with concurrent.futures.ThreadPoolExecutor(jobs) as pool, open(f'{out}/log.jsonl', 'a') as f:
        rows = []
        for r in pool.map(one, [(h, s) for s in range(seeds) for h in 'AC']): rows.append(r); f.write(json.dumps(r) + '\n'); f.flush()
    for h in 'AC':
        y = sorted(round(next_step.level(r['loads']), 2) for r in rows if r['how'] == h and r['loads'])
        print(h, 'middle', y[len(y) // 2] if y else None, 'failed', sum(r['how'] == h for r in rows) - len(y), y, '| seconds', round(sum(r['seconds'] for r in rows if r['how'] == h) / seeds))
    for r in rows:
        if r['way']: print('  ', r['way'])
