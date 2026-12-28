"""Is the arrangement what makes a flyer light? spread.py EXE TRIES GRAPHS SEEDS STEPS [WAYS]
Of every graph the lightest of TRIES flyers. Only its pistons stay, as points: in their places times 1 or 3, or shuffled among each other. From there the usual builder goes on: the blocks are all new. Beside that builds from nothing."""
import os, random, statistics as st, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), *4 * ['..'], 'tools'))
import graphs, next_step
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), *4 * ['..'])
exe, (tries, count, seeds, steps) = os.path.abspath(sys.argv[1]), map(int, sys.argv[2:6])
texts = {}
for r in graphs.rows_of(f'{ROOT}/flyers/WIP/experiments/next_step_20261225/out/fate3.jsonl'): texts.setdefault(r['text'], r['moves'])
texts = list(texts.items())[:count]; tmp = tempfile.mkdtemp()
for i, (t, _) in enumerate(texts): open(f'{tmp}/{i}.t', 'w').write(t)
def build(i, seed, *more, env={}):
    said = subprocess.run([exe, 'build', '--timing', f'{tmp}/{i}.t', '--steps', str(steps * texts[i][0].count('word') // 10), '--seed', str(seed), *more], capture_output=True, text=True, env={**os.environ, **env}).stdout
    loads = graphs.loads_in(said); return next_step.level(loads) if loads and '(0 problems)' in said else 99
ways = {'as it is': dict(SPREAD='1'), '3 times': dict(SPREAD='3'), 'shuffled': dict(SPREAD='1', SHUFFLE='1'), 'other connections': dict(SPREAD='1', RECHOOSE='1')}
if len(sys.argv) > 6: ways = {w: ways[w] for w in sys.argv[6].split(',')}
with ThreadPoolExecutor(2) as pool:
    jobs = [(i, s) for i in range(len(texts)) for s in range(1, tries + 1)]
    first = dict(zip(jobs, pool.map(lambda j: build(*j, '-o', f'{tmp}/{j[0]}_{j[1]}.flyer'), jobs)))
    best = {i: min(range(1, tries + 1), key=lambda s: first[i, s]) for i in range(len(texts))}
    jobs = [(i, s, w) for i in range(len(texts)) for s in range(101, 101 + seeds) for w in ways]
    got = dict(zip(jobs, pool.map(lambda j: build(j[0], j[1], '--from', f'{tmp}/{j[0]}_{best[j[0]]}.flyer', env=ways[j[2]]), jobs)))
off = {w: [] for w in (*ways, 'from nothing')}
for i, (_, moves) in enumerate(texts):
    low = first[i, best[i]]; new = [first[i, s] for s in range(1, tries + 1) if s != best[i]]
    print(moves, texts[i][0].count('word'), f'segments: the flyer {low:.2f} |', ' | '.join(f'{w} ' + ' '.join(f'{got[i, s, w]:.2f}' for s in range(101, 101 + seeds)) for w in ways), f'| from nothing, middle {st.median(new):.2f}')
    for w in ways: off[w].append(st.median(got[i, s, w] for s in range(101, 101 + seeds)) - low)
    off['from nothing'].append(st.median(new) - low)
for w, d in off.items(): print(f'{w}: {st.mean(d):+.2f} +- {st.stdev(d) / len(d) ** .5:.2f} above the flyer')
