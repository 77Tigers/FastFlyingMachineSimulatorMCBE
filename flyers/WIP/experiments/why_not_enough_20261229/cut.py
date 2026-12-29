"""Large holes in practice: go on from the flyer of one graph with another graph of that speed. cut.py SEEDS FACTOR EXE..: middle level (best) per EXE, `new`: from nothing with the first one. """
import collections, os, random, statistics as st, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
import compare, graphs, next_step
seeds, factor, exes = int(sys.argv[1]), float(sys.argv[2]), [os.path.abspath(e) for e in sys.argv[3:]]
names = compare.BANK['tune'].split() + compare.BANK['held'].split(); word = lambda n: [l.split()[1] for l in open(compare.timing(n)) if l.startswith('word')]
by = collections.defaultdict(list); [by[len(word(n)[0]), word(n)[0].count('1')].append(n) for n in names]
def one(job):
    exe, timing, start, steps, seed = job; l = graphs.loads_in(subprocess.run([exe, 'build', '--timing', timing, *(['--from', start] if start else []), '--steps', str(steps), '--seed', str(seed)], capture_output=True, text=True, env=dict(os.environ, SPOT='1000')).stdout); return next_step.level(l) if l else 99
diff = []
for group in [g for k, g in by.items() if k[1] >= 5]:
    for a in group:
        for b in group:
            if a == b: continue
            t = compare.timing(b); w = word(b); steps = int(factor * 4e6 / (40 + sum(x.count('1') for x in w))); runs = [(e, t, compare.bank(a), steps, s) for e in exes for s in range(1, seeds + 1)] + [(exes[0], t, None, steps, s) for s in range(1, seeds + 1)]
            with ThreadPoolExecutor(2) as pool: got = list(pool.map(one, runs))
            v = [got[i * seeds:(i + 1) * seeds] for i in range(len(exes) + 1)]; diff.append([st.median(x) for x in v]); print(f'{a[:28]:28} -> {b[:28]:28}', ' | '.join(f'{st.median(x):6.2f} ({min(x):.2f})' for x in v), flush=True)
for i in range(1, len(exes)): d = [x[i] - x[0] for x in diff if x[i] != x[0]]; print(f'{exes[i]}: {len(d)} of {len(diff)} differ, by {st.mean(d):+.2f} +- {st.stdev(d) / len(d) ** .5:.2f}' if len(d) > 1 else d)
