"""A loop of three pushes with one chain, and every way to share its pulls out: fourth_pull.py OUT SECONDS STEPS SEEDS CHAIN [PULLS]
R pushes C, C pushes P and the chain, P pushes R. A segment is pulled in its last slot by one that is 4 ticks earlier, in its second slot by one that is 4 ticks later (like its pusher).
A segment carries at least as many pistons in some move as it makes pushes, so with 12 blocks it may push twice at most. PULLS: how many of the loop's 12 moves are pulls (3 or more)."""
import sys, os, re, subprocess, time, itertools, collections
from concurrent.futures import ThreadPoolExecutor
exe = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), *['..'] * 4, 'target/release/graph-construct.exe'))
out, seconds, steps, seeds, chain = sys.argv[1], *map(int, sys.argv[2:6]); wanted = int(sys.argv[6]) if sys.argv[6:] else 4
os.makedirs(out, exist_ok=True); end = time.time() + seconds; names = ['R', 'C', 'P'] + [f'c{i + 1}' for i in range(chain)]; n = len(names)
phase = [0, 4, 2] + [(2 - 2 * i) % 6 for i in range(chain)]  # slots of 2 ticks: who is pushed starts 2 earlier than its pusher
pusher = [2, 0, 1] + [1] + [2 + i for i in range(1, chain)]
last = lambda v: [s for s in range(n) if s != v and phase[s] == (phase[v] - 2) % 6]; second = lambda v: [s for s in range(n) if s != v and phase[s] == (phase[v] + 2) % 6]
own = [[()] + [((s, 1),) for s in last(v) + second(v)] + [((a, 1), (b, 1)) for a in last(v) for b in second(v)] for v in range(3)]
def graph(pulls):
    new = collections.Counter()
    for v in range(n):
        new[v, 'push', pusher[v]] = 4
        for s, c in (pulls[v] if v < 3 else ()): new[v, 'pull', s] += c; new[v, 'push', pusher[v]] -= c
    word = lambda k: ''.join('10' if (s - k) % 6 < 4 else '00' for s in range(6))
    return '\n'.join(['word ' + word(p) for p in phase] + [f'arrow {v} {k} {s} {c}' for (v, k, s), c in sorted(new.items())]) + '\n'
def build(job):
    i, pulls, seed = job
    if time.time() > end: return None
    p = f'{out}/{i}_{seed}'; open(p + '.t', 'w').write(graph(pulls))
    said = subprocess.run([exe, 'build', '--timing', p + '.t', '--steps', str(steps), '--seed', str(seed), '-o', p + '.flyer'], capture_output=True, text=True).stdout; m = re.search(r'loads \[(.*?)\]', said)
    if not m: return None
    got = list(map(int, m[1].split(', '))); return sum(max(0, l - 14) for l in got), max(got), sum(got[:3]), p.split('/')[-1], ', '.join(f"{names[s]} pulls {names[v]}{' early' if phase[s] == (phase[v] + 2) % 6 else ''}" for v in range(3) for s, _ in pulls[v]), got
sets = [p for p in itertools.product(*own) if sum(map(len, p)) == wanted]
with ThreadPoolExecutor(10) as pool: got = [g for g in pool.map(build, [(i, p, seed) for seed in range(1, seeds + 1) for i, p in enumerate(sets)]) if g]
print(len(sets), 'graphs', len(got), 'builds')
for g in sorted(got)[:14]: print(*g)
