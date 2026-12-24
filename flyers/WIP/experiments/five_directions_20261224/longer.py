"""Builds the lightest graphs of logs again with more steps: longer.py EXE OUT SECONDS STEPS SEEDS TOP LOG.jsonl..   Sorted by what weighs more than 14 per segment."""
import sys, os, re, json, subprocess, time
from concurrent.futures import ThreadPoolExecutor
exe = os.path.abspath(sys.argv[1]); out = sys.argv[2]; seconds, steps, seeds, top = map(int, sys.argv[3:7]); os.makedirs(out, exist_ok=True); end = time.time() + seconds
rows = [(json.loads(l), os.path.basename(os.path.dirname(f))) for f in sys.argv[7:] for l in open(f)]; rows = sorted((r for r in rows if r[0]['loads']), key=lambda r: sum(max(0, l - 14) for l in r[0]['loads']) / len(r[0]['loads']))[:top]
def build(j):
    (r, d), seed = j
    if time.time() > end: return None
    p = f"{out}/{d}_{r['name']}"; open(p + '.t', 'w').write('\n'.join(['word ' + w for w in r['words']] + [f'arrow {v} {k} {s} {c}' for v, k, s, c in r['arrows']]) + '\n')
    m = re.search(r'loads \[(.*?)\]', subprocess.run([exe, 'build', '--timing', p + '.t', '--steps', str(steps), '--seed', str(seed), '-o', f'{p}_{seed}.flyer'], capture_output=True, text=True).stdout)
    if not m: return None
    l = list(map(int, m[1].split(', '))); return round(sum(max(0, x - 14) for x in l) / len(l), 2), max(l), round(sum(l) / len(l), 1), f'{os.path.basename(p)}_{seed}', l
with ThreadPoolExecutor(9) as pool: got = sorted(g for g in pool.map(build, [(r, s) for s in range(1, seeds + 1) for r in rows]) if g)
print(len(got), 'builds; too many per segment, PL, average')
for g in got[:14]: print(*g)
