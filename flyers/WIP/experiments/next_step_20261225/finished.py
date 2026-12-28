"""Many flyers of a few graphs, as they were after round 3 and at the end: finished.py EXE FATE.jsonl OUT.jsonl GRAPHS_PER_SPEED FLYERS STEPS [FIRST_SEED GRAPH,GRAPH..]. The graphs are the first of every speed in the log of fate.py. (EXE prints BLOCKS and FEATURES at round AT, and at the end with END.)"""
import json, os, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), *4 * ['..'], 'tools'))
import graphs
exe, log, out, count, flyers, steps = os.path.abspath(sys.argv[1]), sys.argv[2], sys.argv[3], *map(int, sys.argv[4:7])
texts, tmp = {}, tempfile.mkdtemp()
for r in graphs.rows_of(log): texts.setdefault(r['text'], (r['moves'], r['cycle']))
pick = [(t, s) for speed in sorted(set(texts.values())) for t, s in [x for x in texts.items() if x[1] == speed][:count]]
first, some = int((sys.argv[7:] or [1])[0]), [int(x) for x in sys.argv[8].split(',')] if len(sys.argv) > 8 else range(len(pick))
for i, (t, _) in enumerate(pick):
    with open(f'{tmp}/{i}.t', 'w') as f: f.write(t)
def one(job):
    seed, i = job; text, (moves, cycle) = pick[i]
    said = subprocess.run([exe, 'build', '--timing', f'{tmp}/{i}.t', '--steps', str(steps * text.count('word') // 10), '--builders', '4', '--seed', str(seed)], capture_output=True, text=True, env={**os.environ, 'AT': '3', 'END': '1', 'LEAN': '2.3'})
    b = [json.loads(x[7:]) for x in said.stderr.splitlines() if x.startswith('BLOCKS')]; f = [{k: float(v) for k, v in (y.split('=') for y in x.split()[1:])} for x in said.stderr.splitlines() if x.startswith('FEATURES')]
    if len(b) == 2:
        with open(out, 'a') as o: o.write(json.dumps(dict(text=text, moves=moves, cycle=cycle, seed=seed, steps=steps, early=dict(b[0], features=f[0]), last=dict(b[1], features=f[1]), flies='(0 problems)' in said.stdout)) + '\n')
with ThreadPoolExecutor(4) as pool: list(pool.map(one, [(s, i) for s in range(first, first + flyers) for i in some]))
