"""How light can some segments of a graph get when all others may weigh MORE extra? relief.py EXE STEPS SEEDS MORE NAME=SEGMENT,SEGMENT ..   (`extra` lines of a timing; graphs of graphs.txt)"""
import sys, os, re, subprocess, statistics as st
from concurrent.futures import ThreadPoolExecutor
here = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, here + '/../five_directions_20261224'); import light_back as L
exe, steps, seeds, more = os.path.abspath(sys.argv[1]), sys.argv[2], int(sys.argv[3]), sys.argv[4]
graphs = dict(re.match(r'(\S+)\s*=\s*(.*)', l).groups() for l in open(here + '/graphs.txt') if '=' in l and l[0] != '#')
def one(job):
    n, light, s = job; names, words, arrows = L.parse(graphs[n]); p = f'{here}/out/relief_{n}_{s}'
    open(p + '.t', 'w').write('\n'.join(['word ' + w for w in words] + [f'arrow {v} {k} {x} {m}' for v, k, x, m in arrows] + [f'extra {i} {more}' for i, x in enumerate(names) if x in light]) + '\n')
    r = subprocess.run([exe, 'build', '--timing', p + '.t', '--steps', steps, '--seed', str(s), '-o', p + '.flyer'], capture_output=True, text=True); m = re.search(r'loads \[(.*?)\]', r.stdout + r.stderr)
    return (n, dict(zip(names, map(int, m[1].split(', '))))) if m else (n, (r.stdout + r.stderr)[:150])
asks = [a.split('=') for a in sys.argv[5:]]
with ThreadPoolExecutor(3) as pool: got = list(pool.map(one, [(n, l.split(','), s) for s in range(1, seeds + 1) for n, l in asks]))
for n, l in asks:
    ok = [g for m, g in got if m == n and isinstance(g, dict)]; l = l.split(',')
    if not ok: print(n, [g for m, g in got if m == n][:1]); continue
    b = min(ok, key=lambda g: sum(g[x] for x in l)); print(f"{n:10} light ones: mean {st.mean(sum(g[x] for x in l) / len(l) for g in ok):.1f}, best", b)
