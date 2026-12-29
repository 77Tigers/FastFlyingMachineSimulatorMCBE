"""In what do good flyers differ from what the builder makes of their graphs? features.py EXE(describe) BUILDS FACTOR: for the graphs of the bank in compare.py BUILDS flyers each (kept in out/made/), numbers about power, sides and glue; per number how often the flyer of the bank is on one side of the middle of the built ones, and the correlation with the level within the built ones."""
import collections, json, math, os, statistics as st, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
import compare, graphs, next_step
exe, count, factor = os.path.abspath(sys.argv[1]), int(sys.argv[2]), float(sys.argv[3]); os.makedirs(f'{compare.HERE}/out/made', exist_ok=True)
names = compare.BANK['tune'].split() + compare.BANK['held'].split()
def make(job):
    n, s = job; path = f'{compare.HERE}/out/made/{n}_{factor}_{s}.flyer'
    words = [l for l in open(compare.timing(n)) if l.startswith('word')]
    if not os.path.exists(path): subprocess.run([exe, 'build', '--timing', compare.timing(n), '--steps', str(int(factor * 4_000_000 / (40 + sum(w.count('1') for w in words)))), '--seed', str(s), '-o', path], capture_output=True, env=dict(os.environ, SPOT='1000'))
    return path
def read(n, path):
    said = subprocess.run([exe, 'build', '--timing', compare.timing(n), '--steps', '15000', '--builders', '1'], capture_output=True, text=True, env=dict(os.environ, HINT=path, HINT_KIND='place', SHOW='5')).stdout.splitlines()
    return [json.loads(l[2:]) for l in said if l[:2] == 'P '], [json.loads(l[2:]) for l in said if l[:2] == 'S ']
def look(n, path):
    P, S = read(n, path)
    if not P: return None
    cell = lambda p, r: tuple(a + b for a, b in zip(p['at'], r)); k = len(P); f = {}
    power = collections.Counter(p['power'] for p in P); f['pistons per power'] = k / len(power); f['powers alone'] = sum(c == 1 for c in power.values()) / len(power)
    for kind in ('Redstone', 'Rod', 'Observer'): f['power ' + kind] = len({p['power'] for p in P if p['kind'] == kind}) / len(power)
    f['owner to'] = sum(p['owner'] == p['to'] for p in P) / k; f['owner from'] = sum(p['owner'] == p['from'] for p in P) / k; f['owner third'] = 1 - f['owner to'] - f['owner from']
    needs = collections.Counter((q[0], cell(p, q[1:])) for p in P for q in p['needs']); f['pistons per needed glue'] = sum(needs.values()) / len(needs)
    hold = collections.Counter((q[0], cell(p, q[1:])) for p in P for q in p['needs'][1:]); f['pistons per holder'] = k / len(hold)
    front = collections.Counter((p['to'], cell(p, p['needs'][0][1:])) for p in P); f['pistons per front'] = k / len(front)
    both = [q for q in needs if q in hold and q in front]; f['front is holder too'] = len(both) / len(needs)
    f['held from behind'] = sum(p['needs'][1][1] == p['needs'][1][2] == 0 for p in P if len(p['needs']) > 1) / k
    f['contact far'] = st.mean(abs(p['contact']) for p in P)
    glue = [set(map(tuple, s['glue'])) for s in S]; all = sum(map(len, glue)); f['connecting glue'] = (all - len(needs)) / k; f['glue'] = all / k
    side = lambda g: sum((g[0] + a, g[1] + b, g[2] + c) in s for a, b, c in ((1,0,0),(-1,0,0),(0,1,0),(0,-1,0),(0,0,1),(0,0,-1)))
    d = collections.Counter()
    for s in glue:
        for g in s: d[side(g)] += 1
    f['glue ends'] = d[1] / all; f['glue branches'] = sum(c for x, c in d.items() if x > 2) / all
    along = sum((g[0], g[1], g[2] + 1) in s for s in glue for g in s); f['glue along x'] = along / max(1, all - len(glue))
    lanes = [len({g[:2] for g in s}) for s in glue]; f['lanes per segment'] = st.median(lanes)
    at = [p['at'] for p in P]; near = lambda p: sum(sum(abs(a - b) for a, b in zip(p, q)) == 1 for q in at); f['pistons beside a piston'] = st.mean(map(near, at))
    row = lambda p: sum(p[2] == q[2] and abs(p[0] - q[0]) + abs(p[1] - q[1]) == 1 for q in at); f['same x beside'] = st.mean(map(row, at))
    diag = lambda p: sum(p[2] == q[2] and (abs(p[0] - q[0]), abs(p[1] - q[1])) == (1, 1) for q in at); f['same x diagonal'] = st.mean(map(diag, at))
    box = [max(v) - min(v) for v in zip(*(g for s in glue for g in s))]; f['box yz'] = math.sqrt(box[0] * box[1]); f['box x'] = box[2]
    kinds = {(p['to'], p['from'], p['pull'], p['power']) for p in P}; f['columns per arrow'] = k / len({(p['to'], p['from'], p['pull']) for p in P}); f['size of a share'] = st.mean(p['share'] for p in P)
    mixed = collections.defaultdict(set); [mixed[p['power']].add((p['to'], p['from'], p['pull'])) for p in P]; f['arrows per power'] = st.mean(map(len, mixed.values()))
    return next_step.level([s['load'] for s in S]), f
with ThreadPoolExecutor(2) as pool: made = list(pool.map(make, [(n, s) for n in names for s in range(1, count + 1)]))
with ThreadPoolExecutor(8) as pool:
    good = dict(zip(names, pool.map(lambda n: look(n, compare.bank(n)), names)))
    rows = {n: [r for r in pool.map(lambda s: look(n, make((n, s))), range(1, count + 1)) if r] for n in names}
json.dump(dict(good=good, rows=rows), open(f'{compare.HERE}/out/features.json', 'w'))
names = [n for n in names if good[n] and len(rows[n]) > 2]; print(len(names), 'graphs')
print(f"{'':26}  good   built  | in how many graphs lower, higher | difference in spreads | correlation with the level within a graph")
for f in good[names[0]][1]:
    d = []; low = high = 0; c = []
    for n in names:
        v = [r[1][f] for r in rows[n]]; g = good[n][1][f]; m = st.median(v); low += g < m - 1e-9; high += g > m + 1e-9; sd = st.pstdev(v)
        if sd: d.append((g - st.mean(v)) / sd); L = [r[0] for r in rows[n]]; c.append(st.correlation(v, L) if len(set(L)) > 1 else 0)
    print(f'{f:26} {st.mean(good[n][1][f] for n in names):6.2f} {st.mean(st.mean(r[1][f] for r in rows[n]) for n in names):6.2f}  | {low:2} {high:2} | {st.mean(d) if d else 0:+.2f} | {st.mean(c) if c else 0:+.2f} +- {st.stdev(c) / math.sqrt(len(c)) if len(c) > 1 else 0:.2f}')
