"""Layouts written by hand: designs.py OUT SECONDS STEPS SEEDS NAME=GRAPH..   GRAPH: `NAME:WORD ..; NAME p|l NAME [MOVES], ..` as in light_back.py (A mmmmww, K mmmwmw, G mmwmmw, with how many slots of 2 ticks later).
Shows what weighs more than 14 in all, and the load of every segment by name."""
import sys, os, re, subprocess, time
from concurrent.futures import ThreadPoolExecutor
import light_back as L
out, seconds, steps, seeds = sys.argv[1], *map(int, sys.argv[2:5]); os.makedirs(out, exist_ok=True); end = time.time() + seconds
def build(job):
    name, graph, seed = job
    if time.time() > end: return None
    names, words, arrows = L.parse(graph); p = f'{out}/{name}_{seed}'; made = {v: sum(int(m) for w, _, _, m in arrows if w == v) for v in range(len(words))}
    if set(made.values()) != {4}: return 999, 999, name, seed, 'moves', {names[v]: m for v, m in made.items() if m != 4}
    open(p + '.t', 'w').write('\n'.join(['word ' + w for w in words] + [f'arrow {v} {k} {s} {m}' for v, k, s, m in arrows]) + '\n')
    said = subprocess.run([L.exe, 'build', '--timing', p + '.t', '--steps', str(steps), '--seed', str(seed), '-o', p + '.flyer'], capture_output=True, text=True); said = said.stdout or said.stderr; m = re.search(r'loads \[(.*?)\]', said)
    if not m: return 999, 999, name, seed, said.strip()[:130]
    got = list(map(int, m[1].split(', '))); return sum(max(0, l - 14) for l in got), max(got), name, seed, sum(got), ' '.join(f'{n} {l}' for n, l in zip(names, got))
with ThreadPoolExecutor(int(os.environ.get("JOBS", 8))) as pool: got = [g for g in pool.map(build, [(*a.split('=', 1), s) for s in range(1, seeds + 1) for a in sys.argv[5:]]) if g]
for g in sorted(got, key=lambda g: (g[0], g[1], g[2], g[3])): print(*g)
