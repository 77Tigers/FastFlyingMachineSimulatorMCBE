"""Shares the work of heavy segments: twins.py CORE.flyer OUT SECONDS STEPS SEEDS TWINS [LISTS]   Some segments of a core get a twin that moves the same; whoever moved or was moved by the one may now do so with
either, and the builder chooses. LISTS: which ones, like 1 0,1 1,1 (default: every set of so many)."""
import sys, os, re, subprocess, time, itertools
from concurrent.futures import ThreadPoolExecutor
exe = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), *['..'] * 4, 'target/release/graph-construct.exe'))
core, out, seconds, steps, seeds, many = sys.argv[1], sys.argv[2], *map(int, sys.argv[3:7]); os.makedirs(out, exist_ok=True); end = time.time() + seconds
text = subprocess.run([exe, 'timing', core], capture_output=True, text=True).stdout if core.endswith('.flyer') else open(core).read(); words = re.findall(r'^word (\d+)', text, re.M); n = len(words)
arrows = {(int(v), k, int(s)) for v, k, s in re.findall(r'^arrow (\d+) (push|pull) (\d+)', text, re.M)}
def build(job):
    twins, seed = job
    if time.time() > end: return None
    like = list(range(n)) + list(twins); some = [(v, k, s) for v in range(len(like)) for s in range(len(like)) for k in ('push', 'pull') if (like[v], k, like[s]) in arrows]
    p = f'{out}/{"_".join(map(str, twins))}_{seed}'; open(p + '.t', 'w').write('\n'.join(['word ' + words[s] for s in like] + [f'arrow {v} {k} {s}' for v, k, s in some]) + '\n')
    m = re.search(r'loads \[(.*?)\]', subprocess.run([exe, 'build', '--timing', p + '.t', '--steps', str(steps), '--seed', str(seed), '-o', p + '.flyer'], capture_output=True, text=True).stdout)
    if not m: return None
    got = list(map(int, m[1].split(', '))); return sum(max(0, l - 14) for l in got), max(got), sum(got), p.split('/')[-1], got[:n], got[n:]
sets = [tuple(map(int, a.split(','))) for a in sys.argv[7:]] or list(itertools.combinations_with_replacement(range(n), many))
with ThreadPoolExecutor(8) as pool: got = [g for g in pool.map(build, [(t, seed) for seed in range(1, seeds + 1) for t in sets]) if g]
print(len(got), 'builds; too many, PL, weight, twins and seed')
for g in sorted(got)[:12]: print(*g)
