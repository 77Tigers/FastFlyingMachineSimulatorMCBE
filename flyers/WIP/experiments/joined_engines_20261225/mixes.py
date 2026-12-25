"""Two different engines that grow together: mixes.py EXE OUT MINUTES FLYER FLYER..
For every two engines (also one with itself) and every pair of arrows that make the same kind and number of moves between segments that move alike: the two sources change places, so each engine makes those moves for the other one.
All are looked at by the estimate first, then the best are built twice (200,000 steps per 18 segments), always the one next in line, engine pairs in turns. OUT/log.jsonl keeps all; the flyers with the fewest blocks above 14 per 9 segments stay in OUT."""
import collections, itertools, json, os, re, statistics as st, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor
import grow
exe, out, minutes, flyers = os.path.abspath(sys.argv[1]), sys.argv[2], float(sys.argv[3]), sys.argv[4:]; os.makedirs(out, exist_ok=True); log = os.path.join(out, 'log.jsonl'); end = time.time() + 60 * minutes
word = lambda s: ''.join('1' if (t - s) % 12 in (0, 2, 4, 6) else '0' for t in range(12)); E = {}
for f in flyers:
    starts, jobs = grow.read(exe, f); E[os.path.basename(f)[:-6]] = (starts, {(v, k, s): m for v, j in enumerate(jobs) for (k, s, _), m in j.items()})
graphs = {}
for (a, (sa, ja)), (b, (sb, jb)) in itertools.combinations_with_replacement(E.items(), 2):
    n = len(sa)
    for turn in range(0, 12, 2):  # b so much later: only what fits the arrows counts
        sc = [(s + turn) % 12 for s in sb]
        for (va, ka, ia), ma in ja.items():
            for (vb, kb, ib), mb in jb.items():
                if (ka, ma, sa[va], sa[ia]) != (kb, mb, sc[vb], sc[ib]) or a == b and va > vb: continue
                g = {**ja, **{(v + n, k, s + n): m for (v, k, s), m in jb.items()}}; del g[va, ka, ia], g[vb + n, kb, ib + n]; g[va, ka, ib + n] = ma; g[vb + n, kb, ia] = mb
                graphs[f'{a}+{b}: {ia}{"<>"[ka == "push"]}{va} with {ib}{"<>"[kb == "push"]}{vb}'] = (sa + sc, g)
def text(g): return ''.join(f'word {word(s)}\n' for s in g[0]) + ''.join(f'arrow {v} {k} {s} {m}\n' for (v, k, s), m in sorted(g[1].items()))
def estimate(name):
    lines = text(graphs[name]).splitlines(); words = [l.split()[1] for l in lines if l[0] == 'w']
    said = subprocess.run([exe, 'estimate'], input='\n'.join([f'graph {len(words)} 4 12', *(l for l in lines if l[0] == 'a'), 'steps 100', 'prefer ' + ' '.join(words)]) + '\n', capture_output=True, text=True).stdout
    try: e = json.loads(said); return st.mean(e['loads']) + .1 * e['expected'], [round(x) for x in e['loads']]
    except json.JSONDecodeError: return 99, []
path = os.path.join(out, 'estimates.json'); known = json.load(open(path)) if os.path.exists(path) else {}; new = [g for g in graphs if g not in known]; print(len(graphs), 'mixes,', len(new), 'to estimate', flush=True)
with ThreadPoolExecutor(5) as pool:
    for name, e in zip(new, pool.map(lambda g: estimate(g) if time.time() < end else None, new)):
        if e: known[name] = e
json.dump(known, open(path, 'w'))
rows = [json.loads(l) for l in open(log)] if os.path.exists(log) else []; done = {(r['name'], r['seed']) for r in rows}; over = lambda l: sum(max(0, x - 14) for x in l) * 9 / len(l)
queue = collections.defaultdict(list); [queue[g.split(':')[0]].append(g) for g in sorted((g for g in graphs if g in known), key=lambda g: known[g][0]) if (g, 2) not in done]
while time.time() < end and any(queue.values()):
    for pair in list(queue):
        if not queue[pair] or time.time() > end: continue
        name = queue[pair].pop(0); L = []
        for s in (1, 2):
            f = os.path.join(out, re.sub(r'\W+', '_', name) + f'_{s}'); open(f + '.t', 'w').write(text(graphs[name])); said = subprocess.run([exe, 'build', '--timing', f + '.t', '--steps', str(200000 * len(graphs[name][0]) // 18), '--seed', str(s), '-o', f + '.flyer'], capture_output=True, text=True).stdout; os.remove(f + '.t')
            m = re.search(r'loads \[(.*?)\]', said); l = [int(x) for x in m[1].split(',')] if m and '(0 problems)' in said else None; rows.append(dict(name=name, seed=s, loads=l)); open(log, 'a').write(json.dumps(rows[-1]) + '\n')
            if l and over(l) > 4 and os.path.exists(f + '.flyer'): os.remove(f + '.flyer')
G = collections.defaultdict(list); [G[r['name']].append(r['loads']) for r in rows if r['loads']]; print(len(G), 'built')
P = collections.defaultdict(list); [P[g.split(':')[0]].extend(map(over, L)) for g, L in G.items()]
for p, L in sorted(P.items(), key=lambda x: st.mean(x[1])): print(f'{p:100} {len(L):3} builds, above 14 per 9 segments: mean {st.mean(L):.1f}, best {min(L):.1f}')
for g, L in sorted(G.items(), key=lambda x: st.mean(map(over, x[1])))[:12]: print(f'{g}: {[round(over(l), 1) for l in L]} {sorted(min(L, key=over), reverse=True)} {sum(min(L, key=over))} of {14 * len(L[0])}')
