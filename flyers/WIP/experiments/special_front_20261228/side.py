"""A dead end beside segment 3 of each ladder that makes the far pull on the other back: side.py EXE OUT STEPS SEEDS JOBS LENGTHS [few]. The graph of n4_41 with ladders of LENGTHS segments; the third pull of each back is made by segment 3 of the other ladder (the control) or by the side segment H, that segment 2 pushes PUSHES times and others pull the rest. The fourth pull is outside, or made by segment 2 of the own ladder (whole flyer). With `few` only the four kinds of H that were best in a short run. Lines go to OUT/log.jsonl."""
import concurrent.futures, itertools, json, os, sys
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from backs_help import HERE, graphs, next_step
exe, out, steps, seeds, jobs = os.path.abspath(sys.argv[1]), sys.argv[2], *map(int, sys.argv[3:6]); os.makedirs(out, exist_ok=True)
space = graphs.Space(exe, 4, 12)
words, core = graphs.parse(open(f'{HERE}/../../../extension_bank/n4/n4_41/graph.t').read())


def flyer(long, helper, whole):
    """helper: None or who pulls H, as (0 own or 1 other ladder, segment)."""
    to = lambda s: s // 8 * long + s % 8
    made = {(to(v), k, to(s)): n for (v, k, s), n in core.items() if v < 16 and s < 16 and v % 8 and v % 8 < long and s % 8 < long}
    names = [words[b * 8 + i] for b in (0, 1) for i in range(long)]
    for b in (0, 1):
        end = b * long + long - 1; got = sum(n for (v, _, _), n in made.items() if v == end)
        made[end, 'push', end - 1] += 4 - got
    if helper is not None: names += [words[3], words[11]]
    for b in (0, 1):
        a, o = b * long, (1 - b) * long; far = 2 * long + 1 - b if helper is not None else o + 3
        for s in (a + 1, o + 1, far): made[a, 'pull', s] = 1
        if whole: made[a, 'pull', a + 2] = 1
        else: made[a, 'pull', len(names)] = 1; names.append(words[b * 8 + 2])
        if helper is not None:
            h = 2 * long + b; made[h, 'push', a + 2] = 4 - len(helper)
            for c, i in helper: made[h, 'pull', (b + c) % 2 * long + i] = 1
    return names, made


todo = []
for long in map(int, sys.argv[6].split(',')):
    near = [(0, 3), (0, 4), (0, 5), (1, 0), (1, 1), (1, 3), (1, 4)]
    kinds = [None, (), *((n,) for n in near), *itertools.combinations(near, 2)]
    if 'few' in sys.argv: kinds = [None, (), ((0, 4),), ((0, 4), (1, 3)), ((0, 4), (1, 1))]
    for helper, whole in itertools.product(kinds, (False, True)):
        g = flyer(long, helper, whole)
        if whole and not space.inner(g): continue
        if not whole and not space.inner(flyer(long, helper, True)): continue
        todo += [((whole, long, helper), g, s) for s in ([2, 3, 10, 11, 18, 19, 5, 7] if not whole else [2, 3, 5, 7, 10, 11, 18, 19])[:seeds]]
print(len(todo), 'builds', flush=True)


def one(job):
    key, g, seed = job; name = '_'.join(map(str, key)).replace(' ', '').replace('(', '').replace(')', '').replace(',', '') + f'_{seed}'
    loads = None
    if key[0]: loads = graphs.build(exe, g, steps, seed, f'{out}/{name}', builders=1)
    else:  # a piece: blocks as text
        import subprocess
        with open(f'{out}/{name}.t', 'w') as f: f.write(graphs.text(g))
        said = subprocess.run([exe, 'build', '--timing', f'{out}/{name}.t', '--steps', str(steps * len(g[0]) // 10), '--seed', str(seed), '--builders', '1', '-o', f'{out}/{name}.txt'], capture_output=True, text=True).stdout
        loads = graphs.loads_in(said); loads = loads and loads[:-2]
    return dict(name='side', moves=4, cycle=12, size=len(g[0]), seed=seed, steps=steps, loads=loads, key=key, text=graphs.text(g))


best = {}
with concurrent.futures.ThreadPoolExecutor(jobs) as pool, open(f'{out}/log.jsonl', 'a') as f:
    for r in pool.map(one, todo):
        f.write(json.dumps(r) + '\n'); f.flush(); best.setdefault(r['key'], []).append((next_step.level(r['loads']) if r['loads'] else 99, r['loads']))
for whole in (False, True):
    print('WHOLE FLYER' if whole else 'ONE PULL OUTSIDE')
    some = sorted(((k, v) for k, v in best.items() if k[0] == whole), key=lambda b: min(b[1])[0])
    for key, all in [b for b in some if b[0][2] is None] + [b for b in some if b[0][2] is not None][:6]:
        y, loads = min(all); print(f'{y:6.2f}', key[1], 'per ladder,', 'no H' if key[2] is None else f'H pulled by {key[2]}', sorted(round(a, 2) for a, _ in all), loads)
