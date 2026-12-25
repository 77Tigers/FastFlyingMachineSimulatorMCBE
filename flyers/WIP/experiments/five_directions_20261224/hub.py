"""One segment that several loops share and that does a lot of work (user): LEARNED=prices.json hub.py EXE OUT SECONDS STEPS SEED SEGMENTS JOBS PULLS PARTNERS [PARALLEL]   The solver writes graphs in which segment 0, a mmmmww one, does JOBS
jobs at least, PULLS of them pulls, for PARTNERS others; the other timings are drawn at random. The lightest on paper are built. Prints the hub first."""
import sys, os, re, json, random, subprocess, time
from concurrent.futures import ThreadPoolExecutor
import paper as P
P.exe = os.path.abspath(sys.argv[1]); out = sys.argv[2]; seconds, steps, seed = map(int, sys.argv[3:6]); sizes = list(map(int, sys.argv[6].split(','))); hub = tuple(map(int, sys.argv[7:10])); parallel = int(sys.argv[10]) if sys.argv[10:] else 4
os.makedirs(out, exist_ok=True); began = time.time(); rng = random.Random(seed); inv = {v: k for k, v in P.NAMES.items()}; names = sorted(P.NAMES)
def write(j):
    if time.time() > began + .6 * seconds: return None
    r = random.Random(seed * 10 ** 6 + j); words = [inv['A0']] + [r.choice(names) for _ in range(r.choice(sizes) - 1)]; got = P.solve(words, None, 8, 1, j, limit=18, hub=hub, gives=hub[0] + 3); return got and (got[3], j, words, got[1], got[0])
def build(g):
    if time.time() > began + seconds: return None
    cost, j, words, arrows, seg = g; p = f'{out}/{seed}_{j}'; open(p + '.t', 'w').write('\n'.join(['word ' + w for w in words] + [f'arrow {v} {k} {s} {c}' for v, k, s, c in arrows]) + '\n')
    m = re.search(r'loads \[(.*?)\]', subprocess.run([P.exe, 'build', '--timing', p + '.t', '--steps', str(steps), '--seed', '1', '-o', p + '.flyer'], capture_output=True, text=True).stdout); return dict(name=f'{seed}_{j}', cost=cost, words=words, arrows=arrows, paper=seg, loads=list(map(int, m[1].split(', '))) if m else None)
with ThreadPoolExecutor(parallel) as pool: found = sorted((g for g in pool.map(write, range(100000)) if g), key=lambda g: g[0])
with ThreadPoolExecutor(1) as pool: rows = [r for r in pool.map(build, found) if r and r['loads']]
open(out + '/log.jsonl', 'a').write('\n'.join(map(json.dumps, rows)) + '\n'); print(len(found), 'graphs,', len(rows), 'built')
for r in sorted(rows, key=lambda r: sum(r['loads']) / len(r['loads']))[:8]: print(f"{sum(r['loads']) / len(r['loads']):.1f}", r['name'], ' '.join(P.NAMES[w] for w in r['words']), r['loads'], 'hub:', ' '.join(f"{'pushes' if k == 'push' else 'pulls'} {v}{' x' + str(c) if c > 1 else ''}" for v, k, s, c in r['arrows'] if s == 0))
