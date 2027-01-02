"""How many of the pairs of pistons that share power at the start of a build still do after every round (test builder, SAY=2): bonds.py EXE SEEDS GRAPH.."""
import collections, os, re, subprocess, sys; from concurrent.futures import ThreadPoolExecutor
exe = os.path.abspath(sys.argv[1]); T = '../why_not_enough_20261229/graphs'
def go(j):
    way, g, s = j; return way, re.findall(r'BOND (.*?): (\d+) of (\d+) left, (\d+) in all, ([\d.]+)', subprocess.run([exe, 'build', '--timing', f'{T}/{g}.t', '--steps', '15000', '--builders', '1', '--seed', str(s)], capture_output=True, text=True, env=dict(os.environ, SAY='2', REACH='2', **dict(x.split('=') for x in way.split(',')))).stderr)
sums = collections.defaultdict(lambda: [0, 0, 0, 0, 0])
with ThreadPoolExecutor(3) as pool:
    for way, rows in pool.map(go, [(w, g, s) for w in os.environ.get('WAYS', 'HUBS=0 HUBS=1').split() for g in sys.argv[3:] for s in range(int(sys.argv[2]))]):
        for when, left, first, all_, per in rows: x = sums[way, when]; x[0] += int(left); x[1] += int(first); x[2] += int(all_); x[3] += float(per); x[4] += 1
for (way, when), (left, first, all_, per, n) in sums.items(): print(f'{way:24} {when:8} {100 * left / max(1, first):4.0f}% of the first pairs left, {all_ / n:5.1f} pairs, {per / n:.2f} pistons per power block')
