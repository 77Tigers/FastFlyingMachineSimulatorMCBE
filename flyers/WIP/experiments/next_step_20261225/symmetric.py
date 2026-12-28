"""Are stuck flyers those that have to stay symmetric? symmetric.py EXE GRAPH.t SEEDS [STEPS]    (EXE prints FEATURES with END: symmetric=1 if the flyer still has to be its own image)"""
import collections, os, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), *4 * ['..'], 'tools'))
import graphs
exe, file, seeds = os.path.abspath(sys.argv[1]), sys.argv[2], int(sys.argv[3])
def one(seed):
    said = subprocess.run([exe, 'build', '--timing', file, '--steps', (sys.argv[4:] or ['6000'])[0], '--builders', '1', '--seed', str(seed)], capture_output=True, text=True, env={**os.environ, 'LEAN': '2.3', 'END': '1'}); f = re.search(r'symmetric=([\d.]+)', said.stderr); return seed, float(f[1]) if f else None, max(graphs.loads_in(said.stdout) or [0])
with ThreadPoolExecutor(14) as pool: got = list(pool.map(one, range(1, seeds + 1)))
for asked in (True, False):
    for s in (1.0, 0.0):
        v = [pl for seed, k, pl in got if k == s and (seed % 8 < 4) == asked]; print('begins with symmetric tries' if asked else 'begins without', '| symmetric at the end' if s else '| not symmetric at the end', len(v), sorted(collections.Counter(v).items()))
