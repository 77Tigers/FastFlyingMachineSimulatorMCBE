"""Does melting regions of a finished flyer pay? melt.py EXE STEPS SEEDS LEAST MOST GRAPHS SETTING..
For graphs from the logs a flyer is built with 12000 steps. Then with STEPS more: anew (new), from that flyer by the usual builder (from), and by melting with every SETTING, as MELT=3,INNER=20,HOT=0.2,.. Prints the median level of each."""
import os, random, statistics as st, subprocess, sys, tempfile, time
from concurrent.futures import ThreadPoolExecutor
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), *4 * ['..'])
sys.path.append(os.path.join(ROOT, 'tools'))
import graphs, next_step

exe, (steps, seeds, lo, hi, count), ways = os.path.abspath(sys.argv[1]), map(int, sys.argv[2:7]), ['new', 'from', *sys.argv[7:]]
found = {}
for d in ('score_333', 'score_357_guess', 'score_357', 'N3_from_nothing', 'fam57c', 'bred6'):
    for r in graphs.rows_of(f'{ROOT}/flyers/WIP/experiments/pulled_roots_20261226/out/{d}/log.jsonl'):
        if r['loads'] and lo <= len(r['loads']) <= hi: found.setdefault(r['text'], r)
found = list(found.values()); random.Random(3).shuffle(found)
pick = [[r for r in found if r['moves'] == m][k] for k in range(count) for m in sorted({r['moves'] for r in found})]
tmp = tempfile.mkdtemp()


def run(i, seed, steps, *more, env={}):
    said = subprocess.run([exe, 'build', '--timing', f'{tmp}/{i}.t', '--steps', str(steps * len(pick[i]['loads']) // 10), '--seed', str(seed), *more], capture_output=True, text=True, env={**os.environ, **env})
    loads = graphs.loads_in(said.stdout)
    return next_step.level(loads) if loads and '(0 problems)' in said.stdout else 99, said.stderr.strip()


def begin(i, seed):
    with open(f'{tmp}/{i}.t', 'w') as f: f.write(pick[i]['text'])
    return run(i, seed, 12000, '-o', f'{tmp}/{i}_{seed}.flyer')


def go_on(i, seed, way):
    if way == 'new': return run(i, seed + 100, steps)
    env = dict(x.split('=') for x in way.split(',')) if way != 'from' else {}
    return run(i, seed + 100, steps, '--from', f'{tmp}/{i}_{seed}.flyer', env={**env, 'SAY': '1'} if env else {})


jobs, began = [(i, seed) for seed in range(1, seeds + 1) for i in range(len(pick))], time.time()
with ThreadPoolExecutor(2) as pool:
    start = dict(zip(jobs, pool.map(lambda j: begin(*j), jobs)))
    got = {(j, w): r for w in ways[:2] for j, r in zip(jobs, pool.map(lambda j: go_on(*j, w), jobs))}
print(f'usual ways {time.time() - began:.0f} s', flush=True); began = time.time()
with ThreadPoolExecutor(13) as pool:  # those have one thread each
    todo = [(j, w) for j in jobs for w in ways[2:]]
    got.update(zip(todo, pool.map(lambda t: go_on(*t[0], t[1]), todo)))
print(f'melting {time.time() - began:.0f} s')
for i, r in enumerate(pick):
    print(r['moves'], len(r['loads']), 'segments: start', *(f'{start[i, s][0]:.2f}' for s in range(1, seeds + 1)), *(f'| {n} ' + ' '.join(f'{got[(i, s), w][0]:.2f}' for s in range(1, seeds + 1)) for n, w in enumerate(ways)))
for n, w in enumerate(ways):
    d = [st.mean(got[(i, s), w][0] - got[(i, s), 'new'][0] for s in range(1, seeds + 1)) for i in range(len(pick))]
    print(f'{n} {w:45} against new {st.mean(d):+.2f} +- {st.stdev(d) / len(d) ** .5:.2f}', got[jobs[0], w][1])
