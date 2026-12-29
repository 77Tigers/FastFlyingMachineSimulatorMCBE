"""Does it help to say beforehand which segments are hard? hard.py EXE FACTOR SEEDS GRAPH EXTRA..: EXTRA is e.g. 0:1,4:1 (`extra` lines: segment 0 counts one block heavier while building), or - for none. The levels are those of the real loads."""
import os, statistics as st, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
import compare, graphs, next_step
exe, factor, seeds, n = os.path.abspath(sys.argv[1]), float(sys.argv[2]), int(sys.argv[3]), sys.argv[4]; text = open(compare.timing(n)).read(); steps = int(factor * 4e6 / (40 + sum(l.count('1') for l in text.splitlines() if l.startswith('word')))); os.makedirs('out/hard', exist_ok=True)
def one(job):
    extra, s = job; tag = extra.replace(':', '_').replace(',', '+'); t, o = f'out/hard/{n}_{tag}.t', f'out/hard/{n}_{tag}_{s}.flyer'
    subprocess.run([exe, 'build', '--timing', t, '--steps', str(steps), '--seed', str(s), '-o', o], capture_output=True, env=dict(os.environ, SPOT='1000')); return next_step.level(graphs.look(exe, o)[1]) if os.path.exists(o) else 99
for extra in sys.argv[5:]:
    open(f"out/hard/{n}_{extra.replace(':', '_').replace(',', '+')}.t", 'w', newline='\n').write(text.rstrip('\n') + '\n' + ('' if extra == '-' else ''.join('extra {} {}\n'.format(*e.split(':')) for e in extra.split(','))))
    with ThreadPoolExecutor(2) as pool: v = sorted(pool.map(one, [(extra, s) for s in range(41, 41 + seeds)]))
    print(f'{n} {extra:12} middle {st.median(v):.2f} mean {st.mean(v):.2f} +- {st.stdev(v) / len(v) ** .5:.2f}', [round(x, 2) for x in v], flush=True)
