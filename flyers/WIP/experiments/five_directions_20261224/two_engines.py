"""Two engines whose chains end at the same segment (user, 21:25): two_engines.py OUT SECONDS STEPS SEEDS
An engine is the loop of three pushes of the PL15 flyers with a chain in front. half: the second engine runs half a cycle later and the shared end is mmwmmw, pushed twice by each. same: both at the same time, the end is mmmmww.
works: the shared end may also pull and push in both engines and chains, and the builder chooses."""
import sys, os, re, subprocess, time
from concurrent.futures import ThreadPoolExecutor
exe = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), *['..'] * 4, 'target/release/graph-construct.exe')); out = sys.argv[1]; seconds, steps, seeds = map(int, sys.argv[2:5]); os.makedirs(out, exist_ok=True); end = time.time() + seconds
A = lambda k: ''.join('10' if (s - k) % 6 < 4 else '00' for s in range(6)); G = lambda k: ''.join('10' if (s - k) % 3 < 2 else '00' for s in range(6))
def graph(length, half, works):
    words, fixed, free = [], [], []
    for e in range(2):
        o = len(words); off = 3 * e * half; ph = [0, 4, 2] + [(2 - 2 * i) % 6 for i in range(length)]; words += [A(p + off) for p in ph]; push = [2, 0, 1, 1] + list(range(3, 2 + length)); n = 3 + length
        for v in range(n): (free if works else fixed).append((o + v, 'push', o + push[v], 3 if v < 3 else 4))
        # who pulls the engine in its last slot: the ones that run 4 ticks earlier
        for v, s in ((0, 1), (1, 3), (2, 4 if length > 1 else 0)): (free if works else fixed).append((o + v, 'pull', o + s, 1))
    n = 3 + length; z = len(words); last = (ph[-1] + 0) % 6; g = (last - 2) % 6; words.append(G(g) if half else A(g))
    fixed += [(z, 'push', n - 1, 2), (z, 'push', 2 * n - 1, 2)]
    if works: free += [(v, k, z, 0) for v in range(z) for k in ('pull', 'push')]
    return words, [f'arrow {v} {k} {s} {c}' for v, k, s, c in fixed] + [f'arrow {v} {k} {s}' for v, k, s, _ in free]
def build(j):
    name, (words, arrows), seed = j
    if time.time() > end: return None
    p = f'{out}/{name}_{seed}'; open(p + '.t', 'w').write('\n'.join(['word ' + w for w in words] + arrows) + '\n'); said = subprocess.run([exe, 'build', '--timing', p + '.t', '--steps', str(steps), '--seed', str(seed), '-o', p + '.flyer'], capture_output=True, text=True); m = re.search(r'loads \[(.*?)\]', said.stdout)
    if not m: return 999, 0, name, seed, (said.stdout + said.stderr).strip()[:120]
    l = list(map(int, m[1].split(', '))); n = len(l) // 2; return sum(max(0, x - 14) for x in l), max(l), name, seed, 'engines', l[:3], l[n:n + 3], 'chains', l[3:n], l[n + 3:-1], 'shared', l[-1]
jobs = [(f'{"half" if h else "same"}_{L}{"_works" if w else ""}', graph(L, h, w), s) for s in range(1, seeds + 1) for L in (1, 2, 3) for h in (1, 0) for w in (0, 1)]
with ThreadPoolExecutor(8) as pool: got = sorted((g for g in pool.map(build, jobs) if g), key=lambda g: g[:4])
print(len(got), 'builds; too many, PL')
for g in got[:16]: print(*g)
for g in got[-3:]: print(*g)
