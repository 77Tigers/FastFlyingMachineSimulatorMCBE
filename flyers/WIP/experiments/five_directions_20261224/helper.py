"""One helper with any timing: helper.py FLYER OUT SECONDS STEPS SEED MOVES [HEAVY,HEAVY]   Adds a segment with any word of 4 moves in 12 ticks (odd ticks too) that takes over MOVES moves (1 or 2) of the heavy segments and does
nothing else. Any segment may move the helper. The builder starts from the flyer. Prints how much weighs more than 14, the flyer's segments first."""
import sys, os, re, random, subprocess, time, itertools, collections
from concurrent.futures import ThreadPoolExecutor
exe = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), *['..'] * 4, 'target/release/graph-construct.exe'))
flyer, out, seconds, steps, seed, moves = sys.argv[1], sys.argv[2], *map(int, sys.argv[3:7]); os.makedirs(out, exist_ok=True); end = time.time() + seconds; C = 12
run = lambda *a: subprocess.run([exe, *map(str, a)], capture_output=True, text=True).stdout; text = run('timing', flyer); words = re.findall(r'^word (\d+)', text, re.M); n = len(words); loads = list(map(int, re.search(r'loads \[(.*?)\]', text)[1].split(', ')))
arrows = {(int(v), k, int(s)): int(c) for v, k, s, c in re.findall(r'^arrow (\d+) (push|pull) (\d+) (\d+)$', text, re.M)}; heavy = list(map(int, sys.argv[7].split(','))) if sys.argv[7:] else [s for s in range(n) if loads[s] == max(loads)]
allw = [''.join('1' if t in p else '0' for t in range(C)) for p in itertools.combinations(range(C), 4) if all((b - a) % C >= 2 for a, b in zip(p, p[1:] + p[:1]))]
def rests(w): p = [t for t in range(C) if w[t] == '1']; r = [(b - a) % C - 2 for a, b in zip(p, p[1:] + p[:1])]; return min(''.join(map(str, r[i:] + r[:i])) for i in range(4))
def can(pair):
    v, s = pair; return pair, set() if v == s else {(m[2], int(m[1])) for m in re.finditer(r'^0 +(\d+) (push|pull): (?!.*shoves)', run('behaviours', v, s), re.M)}
with ThreadPoolExecutor(12) as pool: does = dict(pool.map(can, {(w, h) for w in set(words) for h in allw} | {(h, w) for w in set(words) for h in allw}))
jobs = []
for h in allw:
    if {t for w in set(words) for _, t in does[h, w]} != {t for t in range(C) if h[t] == '1'}: continue
    # which moves it takes over: from arrows into heavy segments, or arrows that a heavy segment makes
    ways = [(a, k) for a in arrows if a[0] in heavy or a[2] in heavy for k in ('push', 'pull') if any(k == kind for kind, _ in does[words[a[0]], h])]
    for some in itertools.combinations_with_replacement(ways, moves):
        new = collections.Counter(arrows)
        for a, k in some: new[a] -= 1; new[a[0], k, n] += 1
        if min(new.values()) >= 0: jobs.append((h, some, new))
random.Random(seed).shuffle(jobs)
def build(job):
    i, (h, some, new) = job
    if time.time() > end: return None
    p = f'{out}/{seed}_{i}'; helped = [f'arrow {n} {k} {s}' for s in range(n) for k in ('push', 'pull') if any(k == kind for kind, _ in does[h, words[s]])]
    open(p + '.t', 'w').write('\n'.join(['word ' + w for w in [*words, h]] + [f'arrow {v} {k} {s} {c}' for (v, k, s), c in new.items() if c] + helped) + '\n')
    m = re.search(r'loads \[(.*?)\]', run('build', '--from', flyer, '--timing', p + '.t', '--steps', steps, '--seed', 1, '-o', p + '.flyer'))
    if not m: return i, None
    got = list(map(int, m[1].split(', '))); return sum(max(0, l - 14) for l in got), max(got), f'{seed}_{i}', rests(h), ' '.join(f'{a[2]} {a[1]} {a[0]} -> {k}' for a, k in some), got[:n], got[n:]
with ThreadPoolExecutor(9) as pool: got = [g for g in pool.map(build, enumerate(jobs)) if g]
good = sorted(g for g in got if len(g) > 2); print(len(jobs), 'ways', len(got), 'tried', len(good), 'built; the flyer itself:', sum(max(0, l - 14) for l in loads), loads)
for g in good[:10]: print(*g)
best = collections.defaultdict(lambda: 999)
for g in good: best[g[3]] = min(best[g[3]], g[0])
print('best per kind of helper:', dict(sorted(best.items(), key=lambda x: x[1])))
