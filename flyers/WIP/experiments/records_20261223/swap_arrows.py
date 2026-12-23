"""Which arrows can give a segment all its moves? Keeps the graph of a flyer and gives one segment other arrows (from 1 to 3 segments), then only asks whether it can be built.
swap_arrows.py EXE OUT FLYER   prints per number of arrows how many can be built, and those that can, as: push/pull, ticks from the segment to the source, moves"""
import collections, concurrent.futures, itertools, os, re, subprocess, sys
exe, out, flyer = sys.argv[1:4]; os.makedirs(out, exist_ok=True)
lines = [l for l in subprocess.run([exe, 'timing', flyer], capture_output=True, text=True).stdout.split('\n') if l and not l.startswith('loads')]
assert not any(l.startswith('dot') for l in lines), 'its graph has dots'
words = [l[5:] for l in lines if l.startswith('word')]; arrows = [l for l in lines if l.startswith('arrow')]; c, m = len(words[0]), words[0].count('1')
period = next(t for t in range(1, c + 1) if words[0][t:] + words[0][:t] == words[0])
later = lambda a, b: next(t for t in range(c) if (a[-t:] + a[:-t] if t else a) == b)
def test(job):
    i, (v, new) = job; f = f'{out}/s{i}'
    with open(f + '.t', 'w') as t: t.write('\n'.join([f'word {w}' for w in words] + [a for a in arrows if int(a.split()[1]) != v] + [f'arrow {v} {p} {s} {n}' for (p, s), n in new]) + '\n')
    try: r = subprocess.run([exe, 'build', '--timing', f + '.t', '--steps', '1', '-o', f + '.flyer'], capture_output=True, text=True, timeout=60); r = r.stdout + r.stderr
    except subprocess.TimeoutExpired: r = 'timeout'
    for x in ('.t', '.flyer'):
        if os.path.exists(f + x): os.remove(f + x)
    return 'built' if 'built: PL' in r else 'no' if re.search(rf'moves of segment {v}\b', r) else r.strip().split('\n')[-1][:80]
jobs = []
for v in range(len(words)):
    of = [(p, s) for s in range(len(words)) if s != v for p in ('push', 'pull')]
    for k, splits in ((1, [(m,)]), (2, [(a, m - a) for a in range(2, m, 2)]), (3, [(2, 2, 2)] if m == 6 else [])):
        jobs += [(v, list(zip(who, n))) for who in itertools.combinations(of, k) for n in splits]
with concurrent.futures.ThreadPoolExecutor(6) as pool: got = list(pool.map(test, enumerate(jobs)))
for k in (1, 2, 3):
    print(k, 'arrows:', dict(collections.Counter(g for g, j in zip(got, jobs) if len(j[1]) == k)))
    kinds = collections.Counter(tuple(sorted((p, later(words[v], words[s]) % period, n) for (p, s), n in new)) for g, (v, new) in zip(got, jobs) if g == 'built' and len(new) == k)
    for x, n in kinds.most_common(40): print('  ', n, *[f'{p} {t}: {a}' for p, t, a in x], sep='  ')
