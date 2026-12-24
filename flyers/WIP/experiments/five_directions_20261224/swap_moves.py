"""Changes who makes one or two moves in a flyer and builds on from it: swap_moves.py FLYER OUT SECONDS STEPS SEEDS [PAIRS] [COPIES TIMING HEAVY,HEAVY]   A push or pull of an arrow into a heavy segment goes to any other segment that
could do one of its moves; the builder starts from the flyer. Prints what weighs more than 14 in all, the lightest first. With PAIRS it does two such changes at a time, so many pairs at random.
COPIES: the flyer is so many copies one after the other in the numbers of its segments, and every copy is changed the same way. TIMING has them in that order,
and HEAVY are the ones to relieve."""
import sys, os, re, subprocess, time, random, itertools, collections
from concurrent.futures import ThreadPoolExecutor
exe = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), *['..'] * 4, 'target/release/graph-construct.exe'))
flyer, out, seconds, steps, seeds = sys.argv[1], sys.argv[2], *map(int, sys.argv[3:6]); pairs = int(sys.argv[6]) if sys.argv[6:] else 0; copies = int(sys.argv[7]) if sys.argv[7:] else 1
os.makedirs(out, exist_ok=True); end = time.time() + seconds; run = lambda *a: subprocess.run([exe, *map(str, a)], capture_output=True, text=True)
text = run('timing', flyer).stdout; timing = open(sys.argv[8]).read() if sys.argv[8:] else text; words = re.findall(r'^word (\d+)', timing, re.M); n = len(words); loads = list(map(int, re.search(r'loads \[(.*?)\]', text)[1].split(', ')))
arrows = {(int(v), k, int(s)): int(c) for v, k, s, c in re.findall(r'^arrow (\d+) (push|pull) (\d+) (\d+)$', timing, re.M)}
def can(pair):
    if pair[0] == pair[1]: return pair, set()
    return pair, {(m[2], int(m[1])) for m in re.finditer(r'^0 +(\d+) (push|pull): (?!.*shoves)', run('behaviours', *pair).stdout, re.M)}
with ThreadPoolExecutor(12) as pool: does = dict(pool.map(can, sorted({(a, b) for a in words for b in words})))
heavy = [int(s) for s in sys.argv[9].split(',')] if sys.argv[9:] else [s for s in range(n) if loads[s] >= max(loads)]
# relieving a segment: another one takes over what it carries for a victim, or what moves it changes
one = [(a, (a[0], k, s)) for a in arrows for s in range(n) for k in ('push', 'pull') if s != a[0] and (a[0], k, s) != a and (a[0] in heavy or a[2] in heavy) and a[0] < n // copies and any(k == kind for kind, _ in does[words[a[0]], words[s]])]
def graph(changes):
    new = collections.Counter(arrows)
    for (a, b), j in itertools.product(changes, range(copies)):
        far = lambda x: ((x[0] + j * n // copies) % n, x[1], (x[2] + j * n // copies) % n)
        new[far(a)] -= 1; new[far(b)] += 1
    if min(new.values()) < 0: return None
    return '\n'.join(['word ' + w for w in words] + [f'arrow {v} {k} {s} {c}' for (v, k, s), c in sorted(new.items()) if c]) + '\n'
def build(job):
    i, changes, t, seed = job
    if time.time() > end: return None
    p = f'{out}/{i}_{seed}'; open(p + '.t', 'w').write(t); said = run('build', '--from', flyer, '--timing', p + '.t', '--steps', steps, '--seed', seed, '-o', p + '.flyer'); m = re.search(r'loads \[(.*?)\]', said.stdout)
    if not m: return None
    got = list(map(int, m[1].split(', '))); return sum(max(0, l - 14) for l in got), max(got), sum(got), p.split('/')[-1], ' '.join(f'{a[2]} {a[1]} {a[0]} -> {b[2]} {b[1]} {b[0]}' for a, b in changes), got
rng = random.Random(1); sets = [(c,) for c in one] if not pairs else [tuple(rng.sample(one, 2)) for _ in range(pairs)]
jobs = [(i, c, t, seed) for seed in range(1, seeds + 1) for i, c in enumerate(sets) for t in [graph(c)] if t]
if __name__ == '__main__':
    with ThreadPoolExecutor(10) as pool: got = [g for g in pool.map(build, jobs) if g]
    print(f'{len(one)} changes, {len(jobs)} builds, {len(got)} done, the flyer itself has {sum(max(0, l - 14) for l in loads)} too many: {loads}')
    for g in sorted(got)[:14]: print(*g)
