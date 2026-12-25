"""Two copies of a flyer, the second one some ticks later, that may help each other: offset_copies.py FLYER OUT SECONDS STEPS SEED [OFFSETS]   A few segments, the same in both copies, may also be moved by any segment of the
other copy; the builder chooses who makes which move. OFFSETS: ticks, like 0,2,4 (default: all even ones). Prints how much weighs more than 14, per copy; "joined" is how many moves cross over."""
import sys, os, re, random, subprocess, time, itertools
from concurrent.futures import ThreadPoolExecutor
exe = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), *['..'] * 4, 'target/release/graph-construct.exe'))
flyer, out, seconds, steps, seed = sys.argv[1], sys.argv[2], *map(int, sys.argv[3:6]); os.makedirs(out, exist_ok=True); end = time.time() + seconds; rng = random.Random(seed)
run = lambda *a: subprocess.run([exe, *map(str, a)], capture_output=True, text=True).stdout; text = run('timing', flyer); words = re.findall(r'^word (\d+)', text, re.M); n = len(words); c = len(words[0])
offsets = list(map(int, sys.argv[6].split(','))) if sys.argv[6:] else list(range(0, c, 2)); arrows = [(int(v), k, int(s)) for v, k, s in re.findall(r'^arrow (\d+) (push|pull) (\d+)', text, re.M)]
later = lambda w, d: w[-d:] + w[:-d] if d else w
def build(job):
    i, d, helped = job
    if time.time() > end: return None
    lines = ['word ' + w for w in words] + ['word ' + later(w, d) for w in words] + [f'arrow {v + j * n} {k} {s + j * n}' for j in (0, 1) for v, k, s in arrows] + [f'arrow {v + j * n} {k} {s + (1 - j) * n}' for j in (0, 1) for v in helped for s in range(n) for k in ('push', 'pull')]
    p = f'{out}/{seed}_{i}'; open(p + '.t', 'w').write('\n'.join(lines) + '\n'); said = run('build', '--timing', p + '.t', '--steps', steps, '--seed', '1', '-o', p + '.flyer'); m = re.search(r'loads \[(.*?)\]', said)
    if not m: return None
    got = list(map(int, m[1].split(', '))); t = run('timing', p + '.flyer')
    return round(sum(max(0, l - 14) for l in got) / 2, 1), max(got), f'{seed}_{i}', f'offset {d} helped {helped}', got[:n], got[n:]
sets = [(d, h) for d in offsets for k in (1, 2) for h in itertools.combinations(range(n), k)]; rng.shuffle(sets)
with ThreadPoolExecutor(8) as pool: got = [g for g in pool.map(build, [(i, *s) for i, s in enumerate(sets)]) if g]
print(len(sets), 'ways', len(got), 'builds; too many per copy, PL')
for g in sorted(got)[:12]: print(*g)
