"""Where on the way does it get heavy? trace.py EXE SEEDS GRAPHS WAY..: the middle level after every stage (settled: pistons with their own blocks, connections are an estimate; loose: after changes to that; tight: connected; round0..7)."""
import collections, os, re, statistics as st, subprocess, sys, json
import compare, graphs
sys.path.append(os.path.join(compare.ROOT, 'tools')); import next_step
from concurrent.futures import ThreadPoolExecutor
exe, seeds, names, ways = os.path.abspath(sys.argv[1]), int(sys.argv[2]), compare.SETS.get(sys.argv[3], None) or sys.argv[3].split(','), sys.argv[4:]
def one(job):
    n, w, s = job; env = compare.settings(w, n)
    words = [l for l in open(compare.timing(n)) if l.startswith('word')]; steps = int(.5 * 4_000_000 / (40 + sum(x.count('1') for x in words)))
    said = subprocess.run([exe, 'build', '--timing', compare.timing(n), '--steps', str(steps), '--seed', str(s)], capture_output=True, text=True, env=dict(os.environ, TRACE='1', **env)).stdout
    return [(m[1], next_step.level(json.loads(m[2]))) for m in re.finditer(r'^trace (\w+) (\[.*\])', said, re.M)]
jobs = [(n, w, s) for n in names for w in ways for s in range(1, seeds + 1)]
with ThreadPoolExecutor(2) as pool: got = list(zip(jobs, pool.map(one, jobs)))
for n in names:
    if os.path.exists(compare.bank(n)): print(n, 'the good flyer %.2f' % next_step.level(graphs.look(exe, compare.bank(n))[1]))
    else: print(n)
    for w in ways:
        by = collections.OrderedDict()
        for (a, b, _), t in got:
            if (a, b) == (n, w):
                for k, l in dict(t).items(): by.setdefault(k, []).append(l)
        print('   ', ' '.join(f'{k} {st.median(l):.1f}' for k, l in by.items()), '|', w)
