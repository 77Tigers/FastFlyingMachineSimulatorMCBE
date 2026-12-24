"""Copies of a core, some of its arrows cut and joined to the next copy: cut_join.py CORE.flyer OUT SECONDS STEPS SEED COPIES   Which arrows cross is drawn at random. Prints what weighs more than 14 per copy."""
import sys, os, re, subprocess, time, random
from concurrent.futures import ThreadPoolExecutor
exe = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), *['..'] * 4, 'target/release/graph-construct.exe'))
core, out, seconds, steps, seed, copies = sys.argv[1], sys.argv[2], *map(int, sys.argv[3:7]); os.makedirs(out, exist_ok=True); end = time.time() + seconds
text = subprocess.run([exe, 'timing', core], capture_output=True, text=True).stdout; words = re.findall(r'^word (\d+)', text, re.M); n = len(words)
arrows = [(int(v), k, int(s), int(c)) for v, k, s, c in re.findall(r'^arrow (\d+) (push|pull) (\d+) (\d+)$', text, re.M)]; rng = random.Random(seed)
# turning a copy around changes nothing: what counts is which segments of a copy count as the next one, so only one of each kind of cut is needed
def key(cross):
    least = None
    for m in range(1 << (n - 1)):
        a = [0] + [m >> i & 1 for i in range(n - 1)]; k = tuple((x + a[s] - a[v]) % copies for x, (v, _, s, _) in zip(cross, arrows)); least = k if least is None or k < least else least
    return least
cuts = {}
for _ in range(400):
    c = tuple(int(rng.random() < 0.3) for _ in arrows); k = key(c)
    if any(k): cuts.setdefault(k, c)
def build(job):
    i, cross = job
    if time.time() > end: return None
    lines = ['word ' + w for _ in range(copies) for w in words] + [f'arrow {v + n * j} {k} {s + n * ((j + x) % copies)} {c}' for j in range(copies) for x, (v, k, s, c) in zip(cross, arrows)]
    p = f'{out}/{seed}_{i}'; open(p + '.t', 'w').write('\n'.join(lines) + '\n')
    m = re.search(r'loads \[(.*?)\]', subprocess.run([exe, 'build', '--timing', p + '.t', '--steps', str(steps), '--seed', '1', '-o', p + '.flyer'], capture_output=True, text=True).stdout)
    if not m: return None
    got = list(map(int, m[1].split(', '))); return round(sum(max(0, l - 14) for l in got) / copies, 1), max(got), f'{seed}_{i}', ' '.join(f'{s}{"p" if k == "push" else "l"}{v}' for x, (v, k, s, _) in zip(cross, arrows) if x), got
with ThreadPoolExecutor(8) as pool: got = [g for g in pool.map(build, enumerate(cuts.values())) if g]
print(len(cuts), 'cuts', len(got), 'builds; too many per copy, PL')
for g in sorted(got)[:10]: print(*g)
