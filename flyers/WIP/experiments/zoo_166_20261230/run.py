"""Builds the graphs of zoo.py twice: `total`, as few blocks as possible in all segments together, and `most`, the lowest PL.
For each it asks for the graph's own timing and many others, builds the ones that should be lightest, and gives the best more time; each round also goes on from the lightest flyer.
usage: python run.py JOBS ROUNDS STEPS [NAME..] (all go on with what is in out/log.jsonl)"""
import sys, os, re, json, random, subprocess, time, collections
from concurrent.futures import ThreadPoolExecutor
D = os.path.dirname(os.path.abspath(__file__)); O = D + '/' + os.environ.get('OUT', 'out') + '/'; sys.path.insert(0, D); from zoo import ZOO
X = os.path.abspath(os.environ.get('EXE', 'target/release/gc-light.exe')); AIMS = tuple(os.environ.get('AIMS', 'total most').split())
jobs, rounds, steps, names = int(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3]), sys.argv[4:] or list(ZOO)
os.makedirs(O + 'flyers', exist_ok=True); os.makedirs(O + 't', exist_ok=True)
worth = {'light': lambda l: (sum(x > 2 for x in l), sum(l)), 'total': lambda l: (sum(l), max(l)), 'most': lambda l: (max(l), sum(x == max(l) for x in l), sum(l))}
def run(*a, aim='most', text=None):
    env = {k: v for k, v in os.environ.items() if k not in ('TOTAL', 'LIGHT')}; env.update({'total': {'TOTAL': '1'}, 'light': {'LIGHT': '2'}}.get(aim, {}))
    return subprocess.run([X, *a], capture_output=True, text=True, env=env, input=text or '').stdout
def timings(name):
    """All timings that are found: {file: (estimated blocks, burden)}."""
    n, arrows, m = ZOO[name]; c = 6 * m; rng = random.Random(name)
    head = f'graph {n} {m} {c}\n' + ''.join(f'arrow {v} {k} {s} {x}\n' for v, k, s, x in arrows)
    said = lambda sets: [json.loads(l) for l in run('estimate', '--many', text=''.join(head + (f'words {" ".join(w)}\n' if w else '') + 'end\n' for w in sets)).splitlines()]
    own = said([None])[0]; got = {}
    if own and own['timing'].get('words'): got[tuple(own['timing']['words'])] = own
    pool = [''.join('1' if t in at else '0' for t in range(c)) for at in PLACES[m]]
    part = list(range(n))
    for _ in range(n):
        for v, _, q, _ in arrows: part[v] = part[q] = min(part[v], part[q])
    for _ in range(4):
        sets = set()
        for _ in range(400):
            base = list(rng.choice(list(got))) if got and rng.random() < .8 else [rng.choice(pool) for _ in range(n)]
            for s in rng.sample(range(n), min(n, rng.choice([1, 1, 2, 3, max(1, n // 2)]))): base[s] = rng.choice(pool)
            if len(set(part)) > 1 and rng.random() < .5:
                p, k = rng.choice(part), 2 * rng.randrange(c // 2); base = [w[k:] + w[:k] if part[s] == p else w for s, w in enumerate(rng.choice(list(got)) if got else base)]
            if tuple(base) not in got: sets.add(tuple(base))
        sets = sorted(sets)
        got.update((tuple(a['timing']['words']), a) for a in said(sets) if a and a['timing'].get('words'))
    files = {}
    for k, a in enumerate(got.values()):
        f = f'{O}t/{name}_{k}.t'; open(f, 'w', newline='\n').write(a['timing']['text']); files[f] = (sum(a['loads']), a['burden'])
    return files
def places(m):
    """Starts of moves, two ticks each, that leave the segment at rest at least once for four ticks (see `usualCycle`)."""
    import itertools
    return [s for s in itertools.combinations(range(0, 6 * m, 2), m)]
PLACES = {m: places(m) for m in (1, 2, 3)}
best = {}; seen = collections.Counter()
if os.path.exists(O + 'log.jsonl'):
    for r in map(json.loads, open(O + 'log.jsonl')): best[r['name'], r['aim']] = min(best.get((r['name'], r['aim']), r), r, key=lambda r: worth[r['aim']](r['loads']))
def build(j):
    name, aim, t, old, steps, seed = j; out = f'{O}flyers/{name}_{aim}_{os.getpid()}_{seed}.flyer'; began = time.time()
    text = run('build', '--timing', t, '--steps', str(steps), '--seed', str(seed), '--builders', '1', '-o', out, *(['--from', old] if old else []), aim=aim)
    m = re.search(r'loads \[([\d, ]+)\]', text)
    if not m or '(0 problems)' not in text: return j, None
    return j, dict(name=name, aim=aim, timing=open(t).read(), loads=[int(x) for x in m[1].split(',')], steps=steps, seed=seed, on=bool(old), seconds=round(time.time() - began, 1), flyer=out, t=t)
T = time.time()
with ThreadPoolExecutor(jobs) as p:
    T_OF = dict(zip(names, p.map(timings, names))); print('timings', sum(map(len, T_OF.values())), f'{time.time() - T:.0f} s', flush=True)
    for name in names:
        if not T_OF[name]: print(name, 'HAS NO TIMING')
    names = [n for n in names if T_OF[n]]
    alive = {(n, aim): sorted(T_OF[n], key=lambda f: T_OF[n][f][aim == 'most'])[:max(2, 60 // ZOO[n][0])] + [next(iter(T_OF[n]))] for n in names for aim in AIMS}; seed = random.randrange(10 ** 6)
    first = collections.defaultdict(lambda: (999,)); count = collections.Counter()
    for r in range(rounds):
        todo = []
        for (name, aim), files in alive.items():
            for f in dict.fromkeys(files): todo.append((name, aim, f, None))
            other = [best[name, a] for a in AIMS if (name, a) in best]
            if r: todo += [(name, aim, b['t'], b['flyer']) for b in other for _ in range(3 if ZOO[name][0] < 12 else 1)]
        todo = [(*j, steps * 3 ** r, seed + r * 10 ** 5 + i) for i, j in enumerate(todo)]
        with open(O + 'log.jsonl', 'a') as log:
            for j, row in p.map(build, todo):
                count[j[0], j[1], bool(row)] += 1
                if not row: continue
                log.write(json.dumps(row) + '\n'); key = j[0], j[1]; w = worth[j[1]](row['loads']); first[key, j[2]] = min(first[key, j[2]], w)
                if key not in best or w < worth[j[1]](best[key]['loads']): best[key] = row
                else: os.remove(row['flyer'])
        for key, files in alive.items(): alive[key] = sorted(files, key=lambda f: first[key, f])[:max(3, len(files) // 3)]
        print(f'round {r}: {len(todo)} builds of {steps * 3 ** r} steps, {time.time() - T:.0f} s', flush=True)
print(f'{"":22} {"":4} total: blocks (PL)   lowest PL: PL (blocks)')
for name in names:
    a, b = (best.get((name, aim)) for aim in ('total', 'most'))
    print(f'{name:22} {ZOO[name][0]:4} ', *(f'{sum(x["loads"]):4} (PL{max(x["loads"])})' if x else 'none' for x in (a,)), '  ', f'PL{max(b["loads"])} ({sum(b["loads"])})' if b else 'none', '| failed', count[name, 'total', False] + count[name, 'most', False])
print(f'{time.time() - T:.0f} s')
