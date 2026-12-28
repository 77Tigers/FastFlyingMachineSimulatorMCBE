"""Going on from finished flyers without heat, with and without the habit of placing the pistons of a segment alike: habit.py EXE GRAPH.t FOLDER(of anew.py) STEPS. ALIKE 0 never, 1 fresh each time, 2 always."""
import glob, json, os, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
import numpy as np
exe, file, out, steps = sys.argv[1:5]; w = lambda L: float(np.log(sum(1.6 ** l for l in L)) / np.log(1.6)); made = {p[:-5]: json.load(open(p)) for p in glob.glob(out + '/*.json')}; made = {p: l for p, l in made.items() if l}
def one(j):
    said = subprocess.run([exe, 'build', '--timing', file, '--builders', '1', '--steps', steps, '--seed', str(9001 + 2 * j[2]), '--from', j[0] + '.flyer'], capture_output=True, text=True, env={**os.environ, 'LEAN': '2.3', 'ANEW': '0', 'AFTER': steps, 'ALIKE': str(j[1])}).stderr
    m = re.search(r'^ANEW \d+ \d+ \d+ (\S+) (\d+)', said, re.M); return float(m[1]) - w(made[j[0]]), int(m[2]) - max(made[j[0]])
jobs = [(p, a, s) for p in made for a in (0, 1, 2) for s in range(3)]
with ThreadPoolExecutor(14) as pool: got = dict(zip(jobs, pool.map(one, jobs)))
for a in (0, 1, 2):
    v = np.array([np.mean([got[p, a, s] for s in range(3)], axis=0) for p in made]); print(f'ALIKE={a}: weight {v[:, 0].mean():+.2f} +- {v[:, 0].std() / len(v) ** .5:.2f}, PL {v[:, 1].mean():+.2f}, of {len(v)} flyers')
