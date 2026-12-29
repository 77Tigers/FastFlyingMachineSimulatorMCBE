"""Can the builder find the back alone? back.py EXE FACTOR SEEDS: the PL14 flyer without its chains: only A to I, and J and K, which pull H and I; what moves J and K is outside (`given`). FACTOR times the usual steps of the whole graph. How often are A to I all as light as in the good flyer?"""
import os, statistics as st, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
import compare, graphs, next_step, letters
exe, factor, seeds = os.path.abspath(sys.argv[1]), float(sys.argv[2]), int(sys.argv[3]); n = 'pl14_twenty_one_segments_333'
lines = open(compare.timing(n)).read().splitlines(); words = [l for l in lines if l.startswith('word')]; steps = int(factor * 4e6 / (40 + sum(l.count('1') for l in words)))
order = 'ABCDEFGHIJK'; number = {letters.name[s]: s for s in range(len(words))}; new = {number[c]: i for i, c in enumerate(order)}
text = [words[number[c]] for c in order]
for l in lines:
    p = l.split()
    if p[0] == 'arrow' and int(p[1]) in new and int(p[3]) in new and letters.name[int(p[1])] not in 'JK': text.append(f'arrow {new[int(p[1])]} {p[2]} {new[int(p[3])]} {p[4]}')
text += ['given 9', 'given 10']; os.makedirs('out/back', exist_ok=True); t = 'out/back/back.t'; open(t, 'w', newline='\n').write('\n'.join(text) + '\n')
def one(s):
    r = subprocess.run([exe, 'build', '--timing', t, '--steps', str(steps), '--seed', str(s), '-o', f'out/back/{factor:g}_{s}.flyer'], capture_output=True, text=True, env=dict(os.environ, SPOT='1000')); l = graphs.loads_in(r.stdout)
    if not l and s < 3: print(r.stdout[-300:], r.stderr[-300:])
    return l and l[:9]
with ThreadPoolExecutor(2) as pool: L = [l for l in pool.map(one, range(1, seeds + 1)) if l]
print(f'{factor:g} x: {len(L)} builds, all of A to I at 14 or less: {sum(max(l) <= 14 for l in L)}; levels', sorted(round(next_step.level(l), 2) for l in L), {c: sum(l[i] > 14 for l in L) for i, c in enumerate(order[:9])}, flush=True)
