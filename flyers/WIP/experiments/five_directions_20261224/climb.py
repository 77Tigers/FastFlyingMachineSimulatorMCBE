"""Climbs to lighter flyers by small changes to who makes which move: climb.py OUT SECONDS STEPS SEED KEEP FLYER..   Keeps the KEEP lightest flyers, each with another graph. Every turn takes one of them, gives one, two or three moves
to other segments that can make them (sometimes changes the word of a segment, lets one go or adds one that takes over a move or two), builds on from the flyer, and keeps it if it is light enough. Counts 1.7 ^ (load - 14) for every segment above 14, so the heaviest count most.
OUT/best.json holds the state; OUT/*.flyer the flyers that were kept."""
import sys, os, re, json, random, subprocess, time, collections, threading, math
from concurrent.futures import ThreadPoolExecutor
import paper as P
root = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), *['..'] * 4)); P.exe = root + '/target/release/graph-construct.exe'
out = sys.argv[1]; seconds, steps, seed, keep = map(int, sys.argv[2:6]); os.makedirs(out, exist_ok=True); end = time.time() + seconds; rng = random.Random(seed); lock = threading.Lock(); C = P.C
# EVEN=1: the average over all segments, also those under 14. That climbs better with small graphs
cost = (lambda l: sum(1.7 ** (x - 14) for x in l) / len(l)) if os.environ.get('EVEN') else (lambda l: sum(1.7 ** (x - 14) for x in l if x > 14) + .02 * len(l))
def run(*a): return subprocess.run([P.exe, *map(str, a)], capture_output=True, text=True).stdout
def name(words, arrows):
    look = list(words)
    for _ in range(4): look = [str(hash((look[v], tuple(sorted((k, c, look[s]) for (a, k, s), c in arrows.items() if a == v)), tuple(sorted((k, c, look[a]) for (a, k, s), c in arrows.items() if s == v))))) for v in range(len(words))]
    return tuple(sorted(look))
pool_, seen, count = {}, collections.Counter(), collections.Counter()
def read(f):
    w, a = P.graph_of(f); return w, {(v, k, s): c for v, k, s, c in a}
def add(f, words, arrows, loads):
    k = name(words, arrows)
    if k not in pool_ or cost(loads) < pool_[k][0]:
        pool_[k] = (cost(loads), f, words, arrows, loads)
        for bad in sorted(pool_, key=lambda k: pool_[k][0])[keep:]: del pool_[bad]
        return k in pool_
for f in sys.argv[6:]:
    w, a = read(f); t = run('timing', f)
    if any(s >= len(w) for _, _, s in a) or sum(a.values()) != 4 * len(w) or any(x not in P.NAMES for x in w): print('left out (dots, or other words):', os.path.basename(f)); continue
    add(f, w, a, list(map(int, re.search(r'loads \[(.*?)\]', t)[1].split(', '))))
def can(v, s): return {(kind, t) for t, kind, *_ in P.options(v, s)} if v != s else set()
def change(words, arrows, loads):
    words, new = list(words), collections.Counter(arrows); n = len(words); r = rng.random()
    if r < .08:  # another word for one of them
        x = rng.randrange(n); words[x] = rng.choice(sorted(P.NAMES))
    elif r < .12 and n > 3:  # one goes
        x = rng.randrange(n); words.pop(x); new = collections.Counter({(v - (v > x), k, s - (s > x) if s != x else -1): c for (v, k, s), c in new.items() if v != x}); n -= 1
    elif r < .24 and n < 14:  # one more, that does a move or two of a heavy one
        words.append(rng.choice(sorted(P.NAMES))); n += 1; loads = [*loads, 0]
        for _ in range(rng.choice((1, 1, 2))):
            some = [a for a in new if (loads[a[0]] > 14 or loads[a[2]] > 14 or rng.random() < .1) and any(True for _ in can(words[a[0]], words[-1]))]
            if some: a = rng.choice(some); new[a] -= 1; new[a[0], rng.choice(sorted({k for k, _ in can(words[a[0]], words[-1])})), n - 1] += 1; new += collections.Counter()
    # what no longer works, and some more, goes to others
    sums = collections.Counter(); out_ = collections.Counter()
    for (v, k, s), c in new.items():
        if s >= 0 and any(k == kind for kind, _ in can(words[v], words[s])): out_[v, k, s] += c
    if r >= .24:
        for _ in range(rng.choice((1, 1, 1, 2, 2, 3))):
            weights = [(1 + 3 * max(0, loads[v] - 14) + 3 * max(0, loads[s] - 14)) for v, k, s in out_]; a = rng.choices(list(out_), weights)[0]; out_[a] -= 1
            if not out_[a]: del out_[a]
    for v in range(n):
        have = sum(c for (w, _, _), c in out_.items() if w == v)
        for _ in range(4 - have):
            some = [(k, s) for s in range(n) if s != v for k in ('push', 'pull') if any(k == kind for kind, _ in can(words[v], words[s]))]
            if not some: return None
            k, s = rng.choice(some); out_[v, k, s] += 1
    return words, dict(out_)
def go(i):
    if time.time() > end: return
    with lock:
        ranked = sorted(pool_.values(), key=lambda p: p[0]); parent = ranked[min(int(rng.expovariate(2.5 / len(ranked))), len(ranked) - 1)]; got = change(parent[2], parent[3], parent[4])
        if not got: return
        words, arrows = got; k = name(words, arrows); seen[k] += 1
        if seen[k] > 2 or not any(s in {v for v, _, _ in arrows} for _, _, s in arrows): count['seen'] += 1; return
    p = f'{out}/{seed}_{i}'; open(p + '.t', 'w').write('\n'.join(['word ' + w for w in words] + [f'arrow {v} {q} {s} {c}' for (v, q, s), c in sorted(arrows.items())]) + '\n')
    said = run('build', '--from', parent[1], '--timing', p + '.t', '--steps', steps, '--seed', i % 1000, '-o', p + '.flyer'); m = re.search(r'loads \[(.*?)\]', said); os.remove(p + '.t')
    if not m: count['not built'] += 1; return
    loads = list(map(int, m[1].split(', '))); count['built'] += 1
    with lock:
        first = min(v[0] for v in pool_.values()); kept = add(p + '.flyer', words, arrows, loads)
        if cost(loads) < first - 1e-9: print(f'{seconds - end + time.time():4.0f} s', f'{cost(loads):.2f}', 'too many', sum(max(0, l - 14) for l in loads), loads, os.path.basename(p), flush=True)
    if not kept and os.path.exists(p + '.flyer'): os.remove(p + '.flyer')
with ThreadPoolExecutor(13) as pool: list(pool.map(go, range(200000)))
best = sorted(pool_.values(), key=lambda p: p[0]); print(dict(count)); json.dump([(c, f, w, [[*a, n] for a, n in ar.items()], l) for c, f, w, ar, l in best], open(out + '/best.json', 'w'))
for c, f, w, ar, l in best[:6]: print(f'{c:.2f}', sum(max(0, x - 14) for x in l), l, os.path.basename(f), ' '.join(P.NAMES[x] for x in w))
