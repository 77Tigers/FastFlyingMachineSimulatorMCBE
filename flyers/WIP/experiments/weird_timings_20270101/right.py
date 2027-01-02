"""Are the bonds the right ones? right.py EXE SEEDS NAME..: of the pairs of pistons that share power (who is moved, push or pull, when it fires), how many are in the flyer of the bank for the same graph. At the start and the end of builds with and without bonding, and by chance: two pistons of the record drawn at random."""
import collections, itertools, os, re, subprocess, sys; from concurrent.futures import ThreadPoolExecutor
exe = os.path.abspath(sys.argv[1]); B = '../../../bank'
def bank(name):
    path = os.path.join(B, *name.split('_', 1)) + '.flyer'; P = []
    for line in subprocess.run([exe, 'pistons', path], capture_output=True, text=True).stdout.splitlines():
        if m := re.match(r'(push|pull) (\d+) at', line): P.append([m[1], m[2], None, []])
        elif (m := re.match(r'\s+fires (\d+)', line)) and P and P[-1][2] is None: P[-1][2] = m[1]
        elif m := re.match(r'\s+(\w+\(.*?\)) at (\(.*?\)) x (-?\d+), .* fires true', line): P[-1][3].append(m.groups())
    P = [p for p in P if p[3]]; name = lambda p: f'{p[0]} {p[1]} {p[2]}'; pair = lambda p, q: tuple(sorted((name(p), name(q))))
    all_ = [pair(p, q) for p, q in itertools.combinations(P, 2)]; return {pair(p, q) for p, q in itertools.combinations(P, 2) if set(p[3]) & set(q[3])}, all_
def go(j):
    way, n, s = j; out = subprocess.run([exe, 'build', '--timing', f'../why_not_enough_20261229/out/graphs/{n}.t', '--steps', '15000', '--builders', '1', '--seed', str(s)], capture_output=True, text=True, env=dict(os.environ, SAY='2', **dict(x.split('=') for x in way.split(',')))).stderr
    return way, n, [(w, [tuple(sorted(x.split('|'))) for x in l.split(';') if x]) for w, l in re.findall(r'TYPES (.*?): (.*)', out)]
names = sys.argv[3:]; good = {n: bank(n) for n in names}; tot = collections.defaultdict(lambda: [0, 0])
for n in names: r, a = good[n]; print(f'{n}: {len(r)} kinds of pairs in the record; by chance {100 * sum(p in r for p in a) / len(a):.0f}% of all pairs of pistons'); 
with ThreadPoolExecutor(3) as pool:
    for way, n, rows in pool.map(go, [(w, n, s) for w in ('HUBS=0', 'HUBS=1,REACH=2,COLD=0,TILL=3') for n in names for s in range(int(sys.argv[2]))]):
        for when, pairs in rows:
            if when in ('start', 'round 0', 'round 7'): t = tot[n, way[:6], when]; t[0] += sum(p in good[n][0] for p in pairs); t[1] += len(pairs)
for (n, way, when), (a, b) in tot.items(): print(f'{n[:30]:30} {way} {when:8} {100 * a / max(1, b):3.0f}% of {b} shared pairs are in the record')
