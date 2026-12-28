"""The lightest backs of grow.py once more with many steps: again.py EXE LOG.. OUT MINUTES JOBS SIZES OUTSIDES TOP STEPS. For every number of segments per ladder and every number of moves (per ladder) that come from outside: the TOP lightest are built with STEPS, then the best third with 3 times as many, and so on."""
import collections, json, os, random, subprocess, sys, time; from concurrent.futures import ThreadPoolExecutor
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), *4 * ['..']); sys.path.append(os.path.join(ROOT, 'tools')); import graphs, next_step
exe, *logs, out, minutes, jobs, sizes, outs, top, steps = sys.argv[1:]; exe = os.path.abspath(exe); end = time.time() + 60 * float(minutes); jobs, top, steps = int(jobs), int(top), int(steps); os.makedirs(out, exist_ok=True); log = open(out + '/log.jsonl', 'a')
many = lambda s: [int(x) for x in s.split(',')]; best = {}; dirs = {}
for l in logs:
    for d in graphs.rows_of(l):
        picks = eval(d['graph']); o = sum(j >= len(picks) for w in picks for _, _, j in w); level = next_step.level(d['loads'][:d['core']]); key = len(picks), o
        if key[0] in many(sizes) and o in many(outs) and level < best.get((key, d['text']), (99,))[0]: best[key, d['text']] = level, d['loads'][:d['core']], d['core'], os.path.join(os.path.dirname(l), d['flyer']), picks
def build(job):
    (key, text), steps, from_ = job; level, _, core, old, picks = best[key, text]
    if time.time() > end: return
    n = text.count('word'); path = f'{out}/{key[0]}_{key[1]}_{random.randrange(10 ** 8)}'; to = path + ('.txt' if n > core else '.flyer'); open(path + '.t', 'w').write(text + ''.join(f'given {j}\n' for j in range(core, n))); t = time.time(); seed = random.randrange(10 ** 6)
    try: said = subprocess.run([exe, 'build', '--timing', path + '.t', '--steps', str(steps), '--seed', str(seed), '--builders', '1', '-o', to, *(['--from', old] if from_ and os.path.exists(old) else [])], capture_output=True, text=True, timeout=max(1, end - t)).stdout
    except subprocess.TimeoutExpired: return
    finally: os.remove(path + '.t')
    loads = graphs.loads_in(said)
    if not loads or any(l.startswith('   ') and 'is hit 0' not in l for l in said.splitlines()): return
    log.write(json.dumps(dict(name='grow' if n == core else None, moves=text.split()[1].count('1'), cycle=len(text.split()[1]), size=n, loads=loads, core=core, steps=steps, seed=seed, seconds=round(time.time() - t, 1), graph=str(picks), text=text, flyer=os.path.basename(to))) + '\n'); log.flush(); new = next_step.level(loads[:core])
    if new < best[key, text][0]: best[key, text] = new, loads[:core], core, to, picks
while time.time() < end and top:
    sorts = collections.defaultdict(list); [sorts[k[0]].append(k) for k in sorted(best, key=lambda k: best[k][0])]
    with ThreadPoolExecutor(jobs) as pool: list(pool.map(build, [(k, steps, f) for some in sorts.values() for k in some[:top] for f in (0, 1)]))
    print(steps, 'steps', time.strftime('%H:%M'), flush=True)
    for key in sorted(sorts): k = min(sorts[key], key=lambda k: best[k][0]); print('  per ladder', key[0], 'from outside', key[1], f'{best[k][0]:.2f}', best[k][1], best[k][3], flush=True)
    top //= 3; steps *= 3
