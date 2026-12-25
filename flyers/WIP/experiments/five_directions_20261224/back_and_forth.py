"""Loops that go forward with pushes and back with pulls: back_and_forth.py OUT SECONDS STEPS SEEDS WORD LAG LENGTH,LENGTH..   All segments have the same word, each LAG ticks later than the one that it moves, and it makes all moves
of that. A push moves what is in front, a pull what is behind, so with the right number of each nobody has to reach far. Tries every number of pulled segments, all next to each other in the loop."""
import sys, os, re, subprocess, time
from concurrent.futures import ThreadPoolExecutor
exe = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), *['..'] * 4, 'target/release/graph-construct.exe'))
out, seconds, steps, seeds, word, lag = sys.argv[1], *map(int, sys.argv[2:5]), sys.argv[5], int(sys.argv[6]); lengths = list(map(int, sys.argv[7].split(','))); os.makedirs(out, exist_ok=True); end = time.time() + seconds; c, m = len(word), word.count('1')
later = lambda d: word[-d:] + word[:-d] if d else word
def build(job):
    n, pulled, seed = job
    if time.time() > end: return None
    p = f'{out}/{n}_{pulled}_{seed}'; open(p + '.t', 'w').write('\n'.join(['word ' + later(lag * i % c) for i in range(n)] + [f'arrow {i} {"pull" if i < pulled else "push"} {(i + 1) % n} {m}' for i in range(n)]) + '\n')
    said = subprocess.run([exe, 'build', '--timing', p + '.t', '--steps', str(steps), '--seed', str(seed), '-o', p + '.flyer'], capture_output=True, text=True).stdout; r = re.search(r'PL (\d+), loads \[(.*?)\]', said)
    return (int(r[1]) if r else 999, n, pulled, seed, r[2] if r else said.strip()[:90])
jobs = [(n, k, s) for s in range(1, seeds + 1) for n in lengths if later(lag * n % c) == word for k in range(n + 1)]
with ThreadPoolExecutor(11) as pool: got = [g for g in pool.map(build, jobs) if g]
print('PL, segments, of which pulled, seed, loads (the pulled ones first)')
least = {}
for g in sorted(got): least.setdefault(g[1:3], g)
for g in sorted(least.values()): print(*g)
