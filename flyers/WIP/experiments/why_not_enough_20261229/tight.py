"""Are spare blocks the cause? tight.py EXE FACTOR SEEDS GRAPH..: the holes of segments with spare blocks, once as they are and once with those taken away: an `extra` line makes the segment count as many blocks heavier as it had spare. Filled: no segment is above the limit then, the extra blocks included. If the spare blocks do not matter, it should be as easy.
Three columns: as it is, and how many of those would have passed the harder test by chance, and with the spare blocks taken away."""
import collections, os, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
import compare, graphs
exe, factor, seeds = os.path.abspath(sys.argv[1]), float(sys.argv[2]), int(sys.argv[3]); os.makedirs('out/tight', exist_ok=True); all = collections.defaultdict(lambda: [0, 0, 0, 0])
for n in sys.argv[4:]:
    text = open(compare.timing(n)).read(); steps = int(factor * 4e6 / (40 + sum(l.count('1') for l in text.splitlines() if l.startswith('word')))); good = graphs.look(exe, compare.bank(n))[1]; top = max(good); holes = [s for s in range(len(good)) if good[s] < top]
    # As light as before: not more segments at the limit than in the good flyer (and the tight one).
    def one(job):
        s, k, tight = job; t = f'out/tight/{n}_{s}.t'
        r = subprocess.run([exe, 'build', '--timing', t if tight else compare.timing(n), '--steps', str(steps), '--seed', str(k), '--from', compare.bank(n), '-o', f'out/tight/{n}_{s}_{k}_{int(tight)}.flyer'], capture_output=True, text=True, env=dict(os.environ, SPOT='1000', BREAK='1', BREAK_SEG=str(s)))
        o = f'out/tight/{n}_{s}_{k}_{int(tight)}.flyer'; return graphs.look(exe, o)[1] if os.path.exists(o) else [99] * len(good)
    for s in holes: open(f'out/tight/{n}_{s}.t', 'w', newline='\n').write(text.rstrip('\n') + f'\nextra {s} {top - good[s]}\n')
    jobs = [(s, k, x) for s in holes for k in range(1, seeds + 1) for x in (False, True)]
    with ThreadPoolExecutor(3) as pool: got = dict(zip(jobs, pool.map(one, jobs)))
    sums = [0, 0, 0, 0]
    for (s, k, tight), l in got.items():
        fine = max(l) <= top; hard = fine and l[s] <= good[s]; add = [0, 0, 0, hard] if tight else [1, fine, hard, 0]; sums = [a + b for a, b in zip(sums, add)]; all[top - good[s]] = [a + b for a, b in zip(all[top - good[s]], add)]
    print(f'{n:32} tries {sums[0]}: PL as before {sums[1]}, of those also as light itself {sums[2]} | spare blocks taken away {sums[3]}', flush=True)
for x in sorted(all): print('spare', x, all[x])
