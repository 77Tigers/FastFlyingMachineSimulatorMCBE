"""How does a stuck ring get free? escape.py EXE GRAPH.t LIMIT SEEDS TRIES STEPS WAY..
KIND in the environment: which sort of builder goes on, the seed modulo 8 (odd ones like all segments to do it alike, below 4 symmetric).
Builds SEEDS flyers with 2000 steps; those above PL LIMIT are stuck. Then TRIES times STEPS more from each, in every WAY: settings as MELT=2,MOVE=60 or usual. Escaped: at LIMIT or below."""
import collections, os, re, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), *4 * ['..'], 'tools'))
import graphs
exe, file, (limit, seeds, tries, steps), ways = os.path.abspath(sys.argv[1]), sys.argv[2], map(int, sys.argv[3:7]), sys.argv[7:]; tmp = tempfile.mkdtemp()
def run(seed, steps, *more, env={}):
    said = subprocess.run([exe, 'build', '--timing', file, '--steps', str(steps), '--builders', '1', '--seed', str(seed), *more], capture_output=True, text=True, env={**os.environ, 'LEAN': '2.3', 'END': '1', **env}); f = re.search(r'symmetric=([\d.]+)', said.stderr)
    return max(graphs.loads_in(said.stdout) or [99]), bool(f and float(f[1]))
with ThreadPoolExecutor(14) as pool:
    first = dict(zip(range(1, seeds + 1), pool.map(lambda s: run(s, 2000, '-o', f'{tmp}/{s}.flyer'), range(1, seeds + 1))))
    stuck = {k: [s for s, (pl, y) in first.items() if pl > limit and y == k] for k in (True, False)}; print('stuck:', len(stuck[True]), 'symmetric,', len(stuck[False]), 'others')
    jobs = [(w, s, n) for w in ways for k in stuck for s in stuck[k] for n in range(1, tries + 1)]
    got = dict(zip(jobs, pool.map(lambda j: run(1000 + 8 * j[2] + int(os.environ.get('KIND', 5)), steps, '--from', f'{tmp}/{j[1]}.flyer', env=dict(x.split('=') for x in j[0].split(',')) if j[0] != 'usual' else {})[0], jobs)))
for w in ways:
    print(f'{w:32}', ' | '.join(f'{"symmetric" if k else "others"}: free {sum(got[w, s, n] <= limit for s in v for n in range(1, tries + 1)) / max(1, len(v) * tries):4.0%}, {sum(any(got[w, s, n] <= limit for n in range(1, tries + 1)) for s in v)} of {len(v)} at least once' for k, v in stuck.items()))
