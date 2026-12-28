"""Two copies of a flyer that support each other (the user's idea): twins.py EXE FLYER STEPS SEEDS [heavy|all] [NAME..]
Per arrow X > Y of m moves: X makes only m - k of them, and X' of the other copy the rest, and the same the other way round. Everything is built from nothing, from the graph. `heavy`: only arrows from or to the heaviest segment.
"above" = blocks above 14 per copy. One copy alone is in the table as well."""
import collections, os, re, statistics as st, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
exe, flyer, steps, seeds = os.path.abspath(sys.argv[1]), sys.argv[2], int(sys.argv[3]), int(sys.argv[4]); which = (sys.argv[5:] or ['heavy'])[0]
text = subprocess.run([exe, 'timing', flyer], capture_output=True, text=True).stdout.splitlines()
loads = eval(text[0][6:]); words = [l.split()[1] for l in text if l.startswith('word')]; n = len(words)
arrows = [(int(p[1]), p[2], int(p[3]), int(p[4])) for p in map(str.split, text) if p[0] == 'arrow']; heavy = loads.index(max(loads))
print('loads', loads, 'heavy', heavy, 'its arrows', [a for a in arrows if heavy in (a[0], a[2])], flush=True)
def graph(copies, share=None, k=0):
    out = collections.Counter()
    for i, (dst, kind, src, m) in enumerate(arrows):
        for c in range(copies):
            own = m - (k if i == share else 0)
            if own: out[dst + n * c, kind, src + n * c] += own
            if m - own: out[dst + n * c, kind, src + n * ((c + 1) % copies)] += m - own
    return ''.join(f'word {w}\n' for w in words * copies) + ''.join(f'arrow {d} {t} {s} {m}\n' for (d, t, s), m in out.items())
jobs = {'one copy': (graph(1), 1)}
for i, (dst, kind, src, m) in enumerate(arrows):
    if which == 'heavy' and heavy not in (dst, src): continue
    for k in range(1, m + 1): jobs[f'{src} {kind} {dst}: {k} of {m} by the twin'] = (graph(2, i, k), 2)
jobs = {name: job for name, job in jobs.items() if not sys.argv[6:] or name in sys.argv[6:]}
keep = os.environ.get('KEEP')  # a folder for the flyers
def run(j):
    name, seed = j; t, copies = jobs[name]; p = f"{keep or d}/{re.sub(chr(92) + 'W', '_', name)}"
    if not os.path.exists(p): open(p, 'w').write(t)
    said = subprocess.run([exe, 'build', '--timing', p, '--steps', str(steps * copies), '--seed', str(seed), '-o', f'{p}{seed}.flyer'], capture_output=True, text=True).stdout
    m = re.search(r'loads \[(.*?)\]', said); l = [int(x) for x in m[1].split(',')] if m and '(0 problems)' in said else None
    return name, l
with tempfile.TemporaryDirectory() as d:
    got = collections.defaultdict(list)
    with ThreadPoolExecutor(2) as pool:
        for name, l in pool.map(run, [(name, s) for name in jobs for s in range(1, seeds + 1)]):
            if l: got[name].append(l)
            if len(got[name]) == seeds and l:
                c = jobs[name][1]; over = [sum(max(0, x - 14) for x in l) / c for l in got[name]]; A = [st.mean(l[heavy::n]) for l in got[name]]
                print(f'{name:34} above {st.mean(over):5.1f} +- {st.stdev(over) / len(over) ** .5:.1f}, least {min(over):4.1f} | heavy one {st.mean(A):.1f} | all {st.mean(sum(l) / c for l in got[name]):.1f} | PL {st.mean(map(max, got[name])):.1f}', flush=True)
