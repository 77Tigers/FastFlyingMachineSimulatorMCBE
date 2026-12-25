"""Looks through many graphs of mmmmww segments: the estimate sorts them, then the best are built, a few of every family in turns. A graph is (starts, {(victim, kind, source): moves}).
`run(exe, out, minutes, graphs)`, with graphs = {'FAMILY: NAME': (starts, arrows, how many engines are in it)}. OUT/log.jsonl keeps all builds and goes on where it stopped; flyers with at most 4 blocks above 14 per engine stay in OUT.
All is per engine and never per segment: a mean over the segments gets better by light segments far in front that do nothing."""
import collections, json, os, re, statistics as st, subprocess, time
from concurrent.futures import ThreadPoolExecutor
word = lambda s: ''.join('1' if (t - s) % 12 in (0, 2, 4, 6) else '0' for t in range(12))
def text(g): return ''.join(f'word {word(s)}\n' for s in g[0]) + ''.join(f'arrow {v} {k} {s} {m}\n' for (v, k, s), m in sorted(g[1].items()))
def whole(g):
    """Every segment gets its four moves, at most one of them a pull, and it is one flyer."""
    n = len(g[0]); got, pulls, near = [0] * n, [0] * n, collections.defaultdict(set)
    for (v, k, s), m in g[1].items():
        got[v] += m; pulls[v] += m * (k == 'pull'); near[v].add(s); near[s].add(v)
        if (g[0][s] - g[0][v]) % 12 != (8 if k == 'pull' else 4): return False
    seen, walk = {0}, [0]
    while walk:
        for b in near[walk.pop()] - seen: seen.add(b); walk.append(b)
    return got == [4] * n and max(pulls) <= 1 and len(seen) == n
over = lambda l, engines: sum(max(0, x - 14) for x in l) / engines
def price(loads, engines):
    """What is above 14, and a little for how close the others are: a segment more always costs something, so nothing is gained by adding light ones."""
    return over(loads, engines) + .3 * sum(1.6 ** (x - 14) for x in loads) / engines
def run(exe, out, minutes, graphs, steps=200000, seeds=2):
    exe = os.path.abspath(exe); os.makedirs(out, exist_ok=True); log, end = os.path.join(out, 'log.jsonl'), time.time() + 60 * minutes; path = os.path.join(out, 'estimates.json')
    def estimate(g):
        if time.time() > end: return None
        lines = text(g).splitlines(); words = [l.split()[1] for l in lines if l[0] == 'w']
        said = subprocess.run([exe, 'estimate'], input='\n'.join([f'graph {len(words)} 4 12', *(l for l in lines if l[0] == 'a'), 'steps 100', 'prefer ' + ' '.join(words)]) + '\n', capture_output=True, text=True).stdout
        try: e = json.loads(said); return [price(e['loads'], g[2]) + .3 * e['expected'], sum(e['extra'])]
        except json.JSONDecodeError: return [99, 0]
    known = json.load(open(path)) if os.path.exists(path) else {}; new = [g for g in graphs if g not in known]; print(len(graphs), 'graphs,', len(new), 'to estimate', flush=True)
    with ThreadPoolExecutor(5) as pool:
        for name, e in zip(new, pool.map(lambda g: estimate(graphs[g]), new)):
            if e: known[name] = e
    json.dump(known, open(path, 'w')); rows = [json.loads(l) for l in open(log)] if os.path.exists(log) else []; done = {(r['name'], r['seed']) for r in rows}
    queue = collections.defaultdict(list); [queue[g.split(':')[0]].append(g) for g in sorted((g for g in graphs if g in known), key=lambda g: known[g][0]) if (g, seeds) not in done]
    while time.time() < end and any(queue.values()):
        for family in list(queue):
            if not queue[family] or time.time() > end: continue
            name = queue[family].pop(0)
            for s in range(1, seeds + 1):
                f = os.path.join(out, re.sub(r'\W+', '_', name) + f'_{s}'); open(f + '.t', 'w').write(text(graphs[name]))
                said = subprocess.run([exe, 'build', '--timing', f + '.t', '--steps', str(steps * len(graphs[name][0]) // 18), '--seed', str(s), '-o', f + '.flyer'], capture_output=True, text=True).stdout; os.remove(f + '.t'); m = re.search(r'loads \[(.*?)\]', said)
                rows.append(dict(name=name, engines=graphs[name][2], seed=s, loads=[int(x) for x in m[1].split(',')] if m and '(0 problems)' in said else None)); open(log, 'a').write(json.dumps(rows[-1]) + '\n')
                if rows[-1]['loads'] and over(rows[-1]['loads'], graphs[name][2]) > 4 and os.path.exists(f + '.flyer'): os.remove(f + '.flyer')
    show(rows, known)
def show(rows, known):
    G = collections.defaultdict(list); [G[r['name']].append((r['loads'], r['engines'])) for r in rows if r['loads']]; F = collections.defaultdict(list); [F[g.split(':')[0]].extend(over(*l) for l in L) for g, L in G.items()]; print(len(G), 'graphs built')
    for f, L in sorted(F.items(), key=lambda x: st.mean(x[1])): print(f'{f:90} {len(L):3} builds, above 14 per engine: mean {st.mean(L):.1f}, best {min(L):.1f}')
    for g, L in sorted(G.items(), key=lambda x: st.mean(price(*l) for l in x[1]))[:14]: b = min(L, key=lambda l: price(*l))[0]; print(f'{g}: {[round(over(*l), 1) for l in L]} | {sorted(b, reverse=True)} {sum(b)} of {14 * len(b)}, estimate {known.get(g, [0])[0]:.1f}')
