"""Learns, writes graphs that the guess likes, builds them, and so on: every part a short command.
hunt.py think SECONDS SEED SIZES [N]   learns from all logs, changes graphs step by step (only guessing) and writes the N best to out/next.json, the same number for every size (SIZES like 5,6,7)
hunt.py spread SEED SIZES N            instead of think: light graphs with chains in front and as copies, not chosen by the guess
FAR=40000: what the guess is about, builds of so many steps. AWAY=1: no graphs of known_families.json
hunt.py build SECONDS STEPS            builds those of out/next.json one at a time and adds them to out/log.jsonl
hunt.py again SECONDS STEPS TOP [SIZES]  builds the TOP best graphs of the log for longer
hunt.py long SECONDS STEPS SEED        builds light and not so light graphs of the logs for longer, to learn from
hunt.py learn [SEED]                    only learns, also from the climbs (out/c_*/log.jsonl)
hunt.py show [N]                       the best so far"""
import sys, os, re, json, random, subprocess, time, collections, pickle, math, threading
import numpy as np
import feats as F, data
here = os.path.dirname(os.path.abspath(__file__)); root = os.path.abspath(here + '/../../../..'); exe = os.environ.get('GC', root + '/target/release/graph-construct.exe'); OUT = here + '/' + os.environ.get('OUT', 'out/hunt'); LOG = OUT + '/log.jsonl'; os.makedirs(OUT, exist_ok=True); FAR = int(os.environ.get('FAR', 5000))
def name(words, arrows):
    """The same for graphs that only differ in the numbers of their segments or in when the clock starts, nearly always."""
    look = [F.BASE[F.NAMES[w][0]] for w in words]; into, back = [[] for _ in words], [[] for _ in words]
    for v, k, s, c in arrows: e = F.key(words[v], words[s]) * 32 + (k == 'pull') * 16 + c; into[v].append((e, s)); back[s].append((e, v))
    for _ in range(4): look = [hash((look[v], tuple(sorted([hash((e, look[s])) for e, s in into[v]])), tuple(sorted([hash((e, look[a], 1)) for e, a in back[v]])))) for v in range(len(words))]
    return tuple(sorted(look))
def cost(l, limit=14):
    """Per segment, the heaviest count most. l: ... x segments."""
    return np.mean(np.exp((np.asarray(l) - limit) / 2), -1)
def fine(words, arrows):
    """Everything hangs together in both directions; only what is right at the front may move nobody."""
    left = set(range(len(words)))
    while True:
        gives = {s for v, _, s, _ in arrows if v in left}
        if left <= gives: break
        left &= gives
    if len(left) < 2: return False
    go, come = collections.defaultdict(set), collections.defaultdict(set)
    for v, _, s, _ in arrows:
        if v in left and s in left: go[s].add(v); come[v].add(s)
    for g in (go, come):
        first = min(left); seen, todo = {first}, [first]
        while todo:
            for y in g[todo.pop()] - seen: seen.add(y); todo.append(y)
        if len(seen) < len(left): return False
    return True
KIND = {(v, s): tuple(k for k in ('push', 'pull') if F.ways(v, s, k)) for v in F.WORDS for s in F.WORDS}
def change(words, arrows, rng, loads=None, most=8):
    """One to three moves to somebody else, or another word for a segment. None if that cannot be moved."""
    words = list(words); new = collections.Counter({(v, k, s): c for v, k, s, c in arrows}); n = len(words); r = rng.random()
    if r < .15: words[rng.randrange(n)] = rng.choice(F.WORDS)
    elif r < .22:  # two change places in the graph
        a, b = rng.sample(range(n), 2); words[a], words[b] = words[b], words[a]
    elif r < .32 and n > 3:  # one gives all its jobs of one partner to another
        a = rng.choice(list(new)); s = rng.randrange(n); c = new.pop(a)
        if s != a[0]: new[a[0], a[1], s] += c
    else:
        for _ in range(rng.choice((1, 1, 1, 2, 2, 3))):
            keys = list(new); w = [1 + 2 * max(0, loads[v] - 15) + 2 * max(0, loads[s] - 15) for v, _, s in keys] if loads is not None else None; a = rng.choices(keys, w)[0]; new[a] -= 1; new += collections.Counter()
    new = collections.Counter({a: c for a, c in new.items() if a[1] in KIND[words[a[0]], words[a[2]]]}); have = collections.Counter()
    for (v, _, _), c in new.items(): have[v] += c
    for v in range(n):
        some = [(k, s) for s in range(n) if s != v for k in KIND[words[v], words[s]]]
        if have[v] < 4 and not some: return None
        for _ in range(4 - have[v]):
            old = [(k, s) for (a, k, s) in new if a == v]; k, s = rng.choice(old) if old and rng.random() < .5 else rng.choice(some); new[v, k, s] += 1
    got = [(v, k, s, c) for (v, k, s), c in sorted(new.items())]; jobs = collections.Counter()
    for _, _, s, c in got: jobs[s] += c
    return (words, got) if max(jobs.values()) <= most and fine(words, got) else None
def grow(words, arrows, rng):
    """One segment more: it takes over a move or two, and is moved by anybody."""
    words = list(words) + [rng.choice(F.WORDS)]; n = len(words); new = collections.Counter({(v, k, s): c for v, k, s, c in arrows}); some = [a for a in new if KIND[words[a[0]], words[-1]]]
    if not some: return None
    for _ in range(rng.choice((1, 2, 3))):
        a = rng.choice(some)
        if new[a] > 0: new[a] -= 1; new[a[0], rng.choice(KIND[words[a[0]], words[-1]]), n - 1] += 1
    who = [(k, s) for s in range(n - 1) for k in KIND[words[-1], words[s]]]
    if not who: return None
    a = rng.choices(who, k=2)
    for i in range(4): k, s = rng.choice(a); new[n - 1, k, s] += 1
    new += collections.Counter(); got = [(v, k, s, c) for (v, k, s), c in sorted(new.items())]; return (words, got) if fine(words, got) else None
def chain(words, arrows, rng):
    """One more in front of a segment: moved by that one alone, and it takes over one or two of its moves."""
    n = len(words); a = rng.randrange(n); some = [w for w in F.WORDS for k in ('push', 'pull') if (f := F.shares(w, ((words[a], k, 4),))) and KIND[words[a], w]]
    if not some: return None
    w = rng.choice(some); words = list(words) + [w]; new = collections.Counter({(v, k, s): c for v, k, s, c in arrows}); k = rng.choice([k for k in KIND[w, words[a]] if F.shares(w, ((words[a], k, 4),))]); new[n, k, a] = 4
    for _ in range(rng.choice((0, 1, 1, 1, 1, 1, 1, 2, 2))):
        x = rng.choice([x for x in new if x[0] == a and new[x] > 0]); new[x] -= 1; new[a, rng.choice(KIND[words[a], w]), n] += 1
    return words, [(v, k, s, c) for (v, k, s), c in sorted(new.items()) if c]
def twin(words, arrows, rng):
    """One segment becomes two that move the same: each gets moved alike (now and then by another one), and the jobs are shared out."""
    n = len(words); x = rng.randrange(n); words = list(words) + [words[x]]; new = collections.Counter()
    for v, k, s, c in arrows:
        if v == x: new[n, k, s] += c
        for _ in range(c): new[v, k, n if s == x and rng.random() < .5 else s] += 1
    got = [(v, k, s, c) for (v, k, s), c in sorted(new.items())]; return (words, got) if fine(words, got) else None
def copies(words, arrows, rng, k=2):
    """Copies, each some ticks later (0 mostly), some arrows cut and joined to the next copy."""
    n = len(words); d = rng.choice((0, 0, 2, 4, 6)); w = [F.turned(x, (12 - d * j) % 12) for j in range(k) for x in words]; out = []
    for v, q, s, c in arrows:
        cross = rng.random() < .3
        for j in range(k):
            s_ = s + n * ((j + cross) % k)
            if cross and d: 
                if q not in KIND[w[v + n * j], w[s_]]: return None
            out.append((v + n * j, q, s_, c))
    return (w, out) if fine(w, out) else None
def bigger(words, arrows, n, rng):
    """Up to n segments, by copies and by chains in front."""
    g = list(words), list(arrows)
    if 2 * len(words) <= n and rng.random() < .5: g = copies(*g, rng)
    while g and len(g[0]) < n: g = (chain if rng.random() < .8 else grow)(*g, rng)
    return g if g and len(g[0]) == n and F.feats(*g) else None
def spread(seed, sizes, N):
    rng = random.Random(seed); pool = [rs[0] for rs in ranked()[:150]]; out = []
    while len(out) < N:
        n = rng.choice(sizes); r = rng.choice([r for r in pool if len(r['words']) < n]); g = bigger(r['words'], r['arrows'], n, rng)
        if g: out.append(dict(words=g[0], arrows=g[1]))
    json.dump(out, open(OUT + '/next.json', 'w')); print(len(out), 'graphs')
def rows():
    R = read()
    for r in R: r['weight'] = 1 if len(r['words']) < 5 or r['src'] == 'out' else 4
    return R
def read(): return data.load(([data.OLD] if not os.environ.get('NO_OLD') else []) + ([LOG] if os.path.exists(LOG) else []), bank=False)[0]
def learn(seed=0):
    import net, glob
    t = time.time(); R, K = rows(), data.climbs(glob.glob(here + '/out/c_*/log.jsonl')); G = net.Guess(members=5, epochs=int(os.environ.get('EPOCHS', 18)), light=3.).fit(R + K, seed); pickle.dump(G, open(OUT + '/model.pkl', 'wb')); print(len(R), 'graphs and', len(K), 'steps of climbs learned from,', round(time.time() - t), 's', flush=True); return G
def think(seconds, seed, sizes, N):
    import net
    import gclimb, family; away = gclimb.families(os.environ.get('AWAY')); only = bool(os.environ.get('ONLY')); right = lambda w, a: family.family(w, a) not in away and (not only or gclimb.four(w, a))
    began = time.time(); R = rows(); rng = random.Random(seed); model = OUT + '/model.pkl'
    G = pickle.load(open(model, 'rb')) if os.environ.get('SAME') and os.path.exists(model) else learn(seed)
    known = {name(r['words'], r['arrows']) for r in R}; R = [r for r in R if right(r['words'], r['arrows'])] if only else R; print(len(R), 'to start from'); per = 480 // len(sizes); chains = []; best = {}
    for n in sizes:
        pool = sorted((r for r in R if len(r['words']) == n), key=lambda r: cost(r['loads']))[:200]; less = sorted((r for r in R if 5 <= len(r['words']) < n), key=lambda r: cost(r['loads']))[:200]
        for i in range(per):
            g = None
            while g is None:
                if pool and (rng.random() < .7 or not less): r = rng.choice(pool); g = r['words'], r['arrows']
                else:
                    r = rng.choice(less); g = r['words'], r['arrows']
                    g = bigger(*g, n, rng)
                if g and (not F.feats(*g) or only and not right(*g)): g = None
            chains.append([n, *g, 1e2, None, (-1, 0, .5)[i % 3]])
    turn, looked = 0, 0
    while time.time() < began + seconds:
        heat = .12 * (1 - (time.time() - began) / seconds) ** 2 + .005; tries = []
        for i, c in enumerate(chains):
            for _ in range(2):
                g = (c[1], c[2]) if c[4] is None else change(c[1], c[2], rng, c[4]); f = g and (c[4] is None or right(*g)) and F.feats(*g, FAR)
                if f: tries.append((i, *g, f))
        P = G.loads([t[3] for t in tries]); looked += len(tries)
        for (i, w, a, f), p in zip(tries, P):
            c = chains[i]; q = np.log(cost(p)); u = float(q.std()); v = float(q.mean()) + c[5] * u
            if v < c[3] or rng.random() < math.exp((c[3] - v) / heat): c[1:5] = [w, a, v, p.mean(0)]
            best_ = best.setdefault(c[0], {}); k = (tuple(w), tuple(a))
            best_[k] = (float(q.mean()) - .3 * u, p.mean(0), u)
        turn += 1
    picked = []
    for n in sizes:
        words_seen = collections.Counter(); got = 0
        for (w, a), (v, p, u) in sorted(best.get(n, {}).items(), key=lambda x: x[1][0]):
            k = name(w, a); ws = min(tuple(sorted(F.turned(x, j) for x in w)) for j in range(0, 12, 2))
            if k in known or words_seen[ws] >= 4 or not right(w, a): continue
            fam = family.family(w, a)
            if not only and words_seen[fam] >= max(2, N // len(sizes) // 4): continue
            words_seen[fam] += 1; known.add(k); words_seen[ws] += 1; got += 1; picked.append(dict(words=list(w), arrows=list(a), guess=[round(float(x), 1) for x in p], value=round(v, 3), unsure=round(u, 3)))
            if got >= N // len(sizes): break
        if got: print(n, 'segments: best guess', round(min(p['value'] for p in picked if len(p['words']) == n), 2), next(p['guess'] for p in picked if len(p['words']) == n))
    rng.shuffle(picked); json.dump(picked, open(OUT + '/next.json', 'w')); print(turn, 'turns,', looked, 'guesses,', len(picked), 'picked', round(time.time() - began), 's')
def text(words, arrows): return '\n'.join(['word ' + w for w in words] + [f'arrow {v} {k} {s} {c}' for v, k, s, c in arrows]) + '\n'
def build(words, arrows, steps, seed=1, out=None, start=None):
    t = (out or OUT + '/last') + '.t'; open(t, 'w').write(text(words, arrows))  # with --from the builder does not read standard input
    said = subprocess.run([exe, 'build', *(['--from', start] if start else []), '--timing', t, '--steps', str(steps), '--seed', str(seed), '-o', out or OUT + '/last.flyer'], capture_output=True, text=True).stdout; os.remove(t); m = re.search(r'loads \[(.*?)\]', said); return list(map(int, m[1].split(', '))) if m else None
def note(r):
    with open(LOG, 'a') as f: f.write(json.dumps(r) + '\n')
def short(words, arrows): return ' '.join(F.NAMES[w] for w in words) + ' | ' + ' '.join(f"{s}{'p' if k == 'push' else 'l'}{v}{'x' + str(c) if c > 1 else ''}" for v, k, s, c in arrows)
def report(done):
    ok = [r for r in done if r['loads']]; print(len(done), 'builds,', len(ok), 'built')
    if len(ok) > 3 and len(ok[0]['guess']) > 1: print('guess and build go together:', np.corrcoef([np.mean(r['guess']) for r in ok], [np.mean(r['loads']) for r in ok])[0, 1].round(2), '; middle of the average load', np.median([np.mean(r['loads']) for r in ok]).round(1))
    for n in sorted({len(r['words']) for r in ok}):
        x = sorted((r for r in ok if len(r['words']) == n), key=lambda r: cost(r['loads'])); print(n, 'segments: average', np.mean([np.mean(r['loads']) for r in x]).round(2), 'best', *[(round(float(np.mean(r['loads'])), 1), r['loads']) for r in x[:2]])
def go(todo, seconds, steps, jobs=int(os.environ.get('JOBS', 2))):
    from concurrent.futures import ThreadPoolExecutor
    end = time.time() + seconds; lock = threading.Lock()
    def one(j):
        i, p = j
        if time.time() > end: return
        nm = f'9_{int(time.time() * 100)}{i % 10}'; out = f'{OUT}/{nm}.flyer'; l = build(p['words'], p['arrows'], steps, p.get('seed', 1), out); r = dict(name=nm, words=p['words'], arrows=p['arrows'], loads=l, steps=steps, guess=p.get('guess', [0]), unsure=p.get('unsure'))
        if os.path.exists(out) and (steps <= 5000 or cost(l) > 4): os.remove(out)
        with lock: note(r)
        return r
    with ThreadPoolExecutor(jobs) as pool: done = [r for r in pool.map(one, enumerate(todo)) if r]
    report(done); return done
def ranked():
    """Every graph once, its best builds first; longer builds count as they are."""
    b = {}
    for r in rows(): k = name(r['words'], r['arrows']); b.setdefault(k, []).append(r)
    return sorted(b.values(), key=lambda rs: min(float(cost(l)) + (.0 if r['steps'] > 5000 else .0) for r in rs for l in r['runs']))
if __name__ == '__main__':
    what = sys.argv[1]
    if what == 'think': think(float(sys.argv[2]), int(sys.argv[3]), list(map(int, sys.argv[4].split(','))), int(sys.argv[5]) if sys.argv[5:] else 60)
    elif what == 'learn': learn(int(sys.argv[2]) if sys.argv[2:] else 0)
    elif what == 'spread': spread(int(sys.argv[2]), list(map(int, sys.argv[3].split(','))), int(sys.argv[4]))
    elif what == 'build': todo = json.load(open(OUT + '/next.json')); done = go(todo, float(sys.argv[2]), int(sys.argv[3])); json.dump(todo[len(done):], open(OUT + '/next.json', 'w')); print(len(todo) - len(done), 'left')
    elif what == 'long':
        # light and not so light graphs of all logs, to learn what long builds do
        rng = random.Random(int(sys.argv[4])); sizes = range(5, 15); pools = {n: [rs[0] for rs in ranked() if len(rs[0]['words']) == n and all(x['steps'] <= 5000 for x in rs)] for n in sizes}; todo = []
        for _ in range(400):
            n = rng.choice([n for n in sizes if pools[n]]); r = pools[n].pop(min(int(rng.expovariate(1 / (15 + .03 * len(pools[n])))), len(pools[n]) - 1)); todo.append(dict(words=r['words'], arrows=r['arrows'], guess=[float(x) for x in r['loads']]))
        go(todo, float(sys.argv[2]), int(sys.argv[3]))
    elif what == 'again':
        sizes = set(map(int, sys.argv[5].split(','))) if sys.argv[5:] else None; steps = int(sys.argv[3]); todo = []
        for rs in ranked():
            r = rs[0]
            if sizes and len(r['words']) not in sizes or any(x['steps'] >= steps for x in rs): continue
            todo.append(dict(words=r['words'], arrows=r['arrows'], guess=[float(x) for x in r['loads']]))
        for r in sorted((x for x in go(todo[:int(sys.argv[4])], float(sys.argv[2]), steps) if x['loads']), key=lambda r: cost(r['loads']))[:5]: print(r['name'], r['loads'], short(r['words'], r['arrows']))
    else:
        for n in range(3, 17):
            for rs in [x for x in ranked() if len(x[0]['words']) == n][:int(sys.argv[2]) if sys.argv[2:] else 3]:
                r = min(rs, key=lambda r: min(float(cost(l)) for l in r['runs'])); l = min(r['runs'], key=cost); print(n, 'too many', sum(max(0, x - 14) for x in l), l, r['steps'], short(r['words'], r['arrows']))
