"""Only a part of a flyer again, the pistons of the others stay: front.py TIMING FLYER SEGMENT,.. HEAT STEPS SEEDS OUT   Uses the test builder of next_step_20261225 (out/test_builder.patch). Prints the loads of all segments, the lightest part first."""
import os, re, subprocess, sys, chain
from concurrent.futures import ThreadPoolExecutor
timing, flyer, part, heat, steps, seeds, out = sys.argv[1:8]; free = list(map(int, part.split(','))); exe = os.path.join(chain.R, 'target', 'release', 'gc-anew4.exe')
def one(seed):
    said = subprocess.run([exe, 'build', '--timing', timing, '--from', flyer, '--steps', '1', '--seed', str(seed), '-o', f'{out}_{seed}.flyer'], capture_output=True, text=True, env={**os.environ, 'ANEW': str(len(free)), 'SET': part, 'HOT': heat, 'AFTER': steps, 'WHERE': 'near0', 'LEAN': '2.3', 'ALIKE': '0', 'GROW': '1', **({'KEEP': '1'} if os.environ.get('KEEP') else {})}).stdout
    m = re.search(r'^ANEW .* (\S+)$', said, re.M); return (seed, list(map(int, m[1].split(',')))) if m and m[1] != '-' else None
with ThreadPoolExecutor(int(os.environ.get('THREADS', 10))) as pool: got = [r for r in pool.map(one, range(1, int(seeds) + 1)) if r]
got.sort(key=lambda r: sorted((r[1][s] for s in free), reverse=True)); print(len(got), 'of', seeds, 'whole again')
for s, l in got[:4]: print(s, 'part', [l[k] for k in free], 'all', l)
