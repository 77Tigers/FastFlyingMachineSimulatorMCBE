"""Many graphs, short builds, the promising ones longer, by how far they are above a wanted PL: hunt.py EXE OUT SECONDS PL FILE..
Score of a flyer: the blocks above that PL, over all segments (0 = the PL is reached), then how heavy it is. The best sixth goes on to 4 times the steps with
another seed, until the time is over. FIRST (8000): the steps to start with. JOBS (3)."""
import os, re, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor
exe, out, secs, pl, *files = sys.argv[1:]; pl = int(pl); os.environ['SHORT'] = '1'; end = time.time() + float(secs); os.makedirs(out, exist_ok=True)
sys.argv = ['run.py', exe, out, '0', *files]; names = [l.split(':')[0].strip() for f in files for l in open(f) if ':' in l and not l.startswith('#')]
import io, contextlib
with contextlib.redirect_stdout(io.StringIO()): import run  # writes the timings, builds nothing as it has no time
names = [n.replace('*', '_x') for n in names]; best = {}
def one(j):
    n, steps, seed = j
    if time.time() > end: return
    f = f'{out}/{n}_{steps}_{seed}.flyer'
    try: o = subprocess.run([exe, 'build', '--timing', f'{out}/{n}.t', '--steps', str(steps), '--seed', str(seed), '-o', f], capture_output=True, text=True, timeout=120).stdout
    except subprocess.TimeoutExpired: return
    m = re.search(r'loads \[(.*?)\], flies', o)
    if not m: return
    L = list(map(int, m[1].split(','))); s = (sum(max(0, x - pl) for x in L), sum(1.6 ** (x - pl) for x in L), max(L), L, f)
    if n not in best or s < best[n]: best[n] = s
steps, seed = int(os.environ.get('FIRST', '8000')), 1; left = names
while left and time.time() < end:
    with ThreadPoolExecutor(int(os.environ.get('JOBS', '3'))) as p: list(p.map(one, [(n, steps, seed) for n in left]))
    left = sorted((n for n in left if n in best), key=lambda n: best[n][:2]); print(f'{len(left)} graphs with {steps} steps, {int(end - time.time())} s left, best', best[left[0]][:4] if left else '', flush=True)
    left = left[:max(4, len(left) // 6)]; steps, seed = min(steps * 4, 500000), seed + 1
for n in sorted(best, key=lambda n: best[n][:2])[:12]: print(n, best[n][0], round(best[n][1], 1), *best[n][2:4])
