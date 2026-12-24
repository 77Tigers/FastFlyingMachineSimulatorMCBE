"""A longer loop of pushes with fewer chains than laps: few_chains.py OUT SECONDS STEPS SEED LOOP CHAIN,CHAIN..   LOOP segments (3 per lap), a chain of so many segments on the segments 1, 4, 7 .. of it.
Every segment of the loop is pushed three times by the next one and pulled once, in its last slot, by any that is 4 ticks earlier: which one is drawn at random. A chain costs its
segment 4 pistons more, so with one chain for two laps there is more room for blocks."""
import sys, os, re, subprocess, time, random, collections
from concurrent.futures import ThreadPoolExecutor
exe = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), *['..'] * 4, 'target/release/graph-construct.exe'))
out, seconds, steps, seed, loop = sys.argv[1], *map(int, sys.argv[2:6]); chains = list(map(int, sys.argv[6].split(','))); os.makedirs(out, exist_ok=True); end = time.time() + seconds; rng = random.Random(seed)
phase = [(-2 * i) % 6 for i in range(loop)]; pusher = [(i - 1) % loop for i in range(loop)]; names = [f'{"RCP"[i % 3]}{i // 3}' for i in range(loop)]
for k, length in enumerate(chains):
    for j in range(length): p = 3 * k + 1 if j == 0 else len(phase) - 1; phase.append((phase[p] - 2) % 6); pusher.append(p); names.append(f'c{k}{j + 1}')
n = len(phase); last = [[s for s in range(n) if s != v and phase[s] == (phase[v] - 2) % 6] for v in range(loop)]; word = lambda k: ''.join('10' if (s - k) % 6 < 4 else '00' for s in range(6))
draws = list(dict.fromkeys(tuple(rng.choice(some) for some in last) for _ in range(3000)))
def build(i):
    if time.time() > end: return None
    by = draws[i]; a = collections.Counter()
    for v in range(n): a[v, 'push', pusher[v]] = 3 if v < loop else 4
    for v, s in enumerate(by): a[v, 'pull', s] += 1
    p = f'{out}/{seed}_{i}'; open(p + '.t', 'w').write('\n'.join(['word ' + word(p) for p in phase] + [f'arrow {v} {k} {s} {c}' for (v, k, s), c in sorted(a.items())]) + '\n')
    m = re.search(r'loads \[(.*?)\]', subprocess.run([exe, 'build', '--timing', p + '.t', '--steps', str(steps), '--seed', '1', '-o', p + '.flyer'], capture_output=True, text=True).stdout)
    if not m: return None
    got = list(map(int, m[1].split(', '))); return sum(max(0, l - 14) for l in got), max(got), round(3 * sum(got[:loop]) / loop, 1), f'{seed}_{i}', ' '.join(f'{names[s]}>{names[v]}' for v, s in enumerate(by)), got
with ThreadPoolExecutor(6) as pool: got = [g for g in pool.map(build, range(len(draws))) if g]
print(len(got), 'builds; too many, PL, weight per lap')
for g in sorted(got)[:10]: print(*g)
