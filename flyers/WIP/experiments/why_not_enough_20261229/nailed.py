"""The good back nailed down (`fixed`, it may not change), the front taken out and built again; and the other way round. nailed.py EXE GRAPH BACK_COUNT SEEDS FACTORS"""
import os, statistics as st, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
import compare, graphs, next_step
exe, n, back, seeds, factors = os.path.abspath(sys.argv[1]), sys.argv[2], int(sys.argv[3]), int(sys.argv[4]), [float(f) for f in sys.argv[5].split(',')]
text = open(compare.timing(n)).read(); words = [l for l in text.splitlines() if l.startswith('word')]; usual = 4_000_000 / (40 + sum(w.count('1') for w in words)); good = next_step.level(graphs.look(exe, compare.bank(n))[1]); size = len(words)
def one(job):
    out, keep, k, f = job; t = f'{compare.HERE}/out/nailed_{n}_{keep[0]}.t'; open(t, 'w', newline='\n').write(text.rstrip('\n') + '\n' + ''.join(f'fixed {s}\n' for s in keep)) if not os.path.exists(t) else None
    r = subprocess.run([exe, 'build', '--timing', t, '--steps', str(int(f * usual)), '--seed', str(k), '--from', compare.bank(n)], capture_output=True, text=True, env=dict(os.environ, SPOT='1000', BREAK='1', BREAK_SEG=','.join(map(str, out)), HEAT='0.1', SHOW='1'))
    if k == 1: print('     ', [l for l in r.stdout.splitlines() if l.startswith('broken')][:1], r.stderr[-200:], graphs.loads_in(r.stdout))
    l = graphs.loads_in(r.stdout); return next_step.level(l) if l else 99
print(n, f'{good:.2f}')
for f in factors:
    for name, out, keep in (('back nailed', range(back, size), range(back)), ('front nailed', range(back), range(back, size))):
        one((out, keep, 1, .001))
        with ThreadPoolExecutor(2) as pool: v = list(pool.map(one, [(out, keep, k, f) for k in range(1, seeds + 1)]))
        print(f'  {f:g} x: {name:13} as light {sum(x <= good + 1e-6 for x in v)}/{seeds}, middle {st.median(v):.2f}, best {min(v):.2f}', flush=True)
