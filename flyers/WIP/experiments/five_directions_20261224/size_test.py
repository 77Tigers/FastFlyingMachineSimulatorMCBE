"""Does the builder get worse with larger graphs? size_test.py STEPS SEEDS COPIES,COPIES.. FLYER..   Builds so many separate copies of a graph at once, with STEPS steps per copy, so the work per segment is the same. If size itself does no
harm the average weight stays the same, and the heaviest is only the worst of so many draws."""
import sys, os, re, subprocess, collections
from concurrent.futures import ThreadPoolExecutor
exe = os.path.abspath('target/release/graph-construct.exe'); steps, seeds = int(sys.argv[1]), int(sys.argv[2]); out = os.environ['TEMP'] + '/size_test'; os.makedirs(out, exist_ok=True)
def one(j):
    f, k, seed, steps = j; t = subprocess.run([exe, 'timing', f], capture_output=True, text=True).stdout; words = re.findall(r'^word (\d+)', t, re.M); n = len(words); a = re.findall(r'^arrow (\d+) (push|pull) (\d+) (\d+)$', t, re.M)
    p = f'{out}/{os.path.basename(f)[:-6]}_{k}_{seed}_{steps}'; open(p + '.t', 'w').write('\n'.join(['word ' + w for w in words * k] + [f'arrow {int(v) + i * n} {q} {int(s) + i * n} {c}' for i in range(k) for v, q, s, c in a]) + '\n')
    m = re.search(r'loads \[(.*?)\].*?(\d+) ms', subprocess.run([exe, 'build', '--timing', p + '.t', '--steps', str(steps), '--seed', str(seed), '-o', p + '.flyer'], capture_output=True, text=True).stdout); return (f, k, steps), m and (list(map(int, m[1].split(', '))), int(m[2]))
jobs = [(f, k, s, steps * by) for f in sys.argv[4:] for k in map(int, sys.argv[3].split(',')) for by in sorted({1, k}) for s in range(1, seeds + 1)]; got = collections.defaultdict(list)
with ThreadPoolExecutor(6) as pool:
    for key, r in pool.map(one, jobs):
        if r: got[key].append(r)
for (f, k, st), rs in sorted(got.items()): avg = [sum(l) / len(l) for l, _ in rs]; print(f'{os.path.basename(f)[:-6]:32} {k} copies, {st // k:6} steps per copy: average {sum(avg) / len(avg):.2f}, PL {sum(max(l) for l, _ in rs) / len(rs):.1f}, {sum(t for _, t in rs) / len(rs) / 1000:.0f} s ({len(rs)} builds)')
