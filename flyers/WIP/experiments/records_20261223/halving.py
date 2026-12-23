"""Searches over graphs, all arrows given. Every graph gets a short build; the best third of those that had as many steps get four times as many, and so on
(asynchronous successive halving), so bad graphs cost little and good ones get minutes.
How heavy: log_g of the mean of g^L over segments, g = 1.6: near the mean if the load is spread, and more if a few segments are heavy.
With TARGET=PL in the environment: the blocks above that PL, sum of 2^(L - PL) - 1.
New graphs: a small pattern with random arrows (3 to 5 segments), a pattern of 1 to 4 segments that comes back 2 to 6 times around a ring, each time some ticks later or not,
or a change of a good graph: another source, another segment, one less, or two arrows that swap a move.
halving.py EXE OUT SECONDS WORD [FLYER..]   WORD: one of the words; the others are its shifts by 2 ticks. FLYERs: graphs to start from, timings (.t), or folders of them. No graph is built from the start twice.
halving.py EXE OUT check COUNT WORD   how well a short build tells what a long one gives: the same random graphs with every number of steps."""
import collections, concurrent.futures, itertools, json, math, os, random, re, subprocess, sys, threading, time
STEPS = [5000, 20000, 80000, 320000, 1280000, 5120000]
exe, out, what = sys.argv[1:4]
os.makedirs(out, exist_ok=True)
rng, lock, number = random.Random(), threading.Lock(), itertools.count()
def later(word, t): t %= len(word); return word[-t:] + word[:-t] if t else word
def ask(*args): return subprocess.run([exe, *args], capture_output=True, text=True).stdout.split('\n')

class Graph:
    """words, and arrows {(victim, pull, source): moves}"""
    def __init__(self, words, arrows): self.words, self.arrows = list(words), {k: m for k, m in arrows.items() if m}
    def text(self): return ''.join(f'word {w}\n' for w in self.words) + ''.join(f'arrow {v} {"pull" if p else "push"} {s} {m}\n' for (v, p, s), m in sorted(self.arrows.items()))
    def whole(self):
        near, seen, todo = collections.defaultdict(set), {0}, [0]
        for v, _, s in self.arrows: near[v].add(s); near[s].add(v)
        while todo:
            for o in near[todo.pop()] - seen: seen.add(o); todo.append(o)
        return len(seen) == len(self.words)
    def name(self):
        """The same for the same graph, whatever the order of its segments and the tick at which it starts."""
        def at(t):
            colour = [later(w, t) for w in self.words]
            for _ in self.words:
                colour = [hash((colour[o], *sorted((v == o, p, m, colour[s if v == o else v]) for (v, p, s), m in self.arrows.items() if o in (v, s)))) for o in range(len(colour))]
            return hash(tuple(sorted(colour)))
        return min(at(t) for t in range(0, c, 2))

def possible(words):
    """Per two words whether one can push or pull the other at all."""
    kinds = sorted(set(words)); lines = [l.split() for l in ask('free', *kinds, *kinds) if l.startswith('arrow')]
    return {(kinds[int(a[1]) % len(kinds)], a[2] == 'pull', kinds[int(a[3]) % len(kinds)]) for a in lines}
def moves(m):
    """How a segment gets its moves: often from two or three arrows."""
    parts = [p for p in ((m,), (m // 2, m - m // 2), (m // 2, m - m // 2), (m - 1, 1), (m // 2, 1, m - m // 2 - 1)) if all(p)]
    return rng.choice(parts)
def sources(v, words, m):
    """Random arrows into v."""
    all_ = [(p, s) for s in range(len(words)) for p in (False, True) if s != v and (words[v], p, words[s]) in can]
    got = {}
    for n in moves(m):
        if not all_: return None
        p, s = all_.pop(rng.randrange(len(all_))); got[v, p, s] = n
    return got
def small():
    n = rng.choice((3, 4, 4, 4, 5)); words = kinds[:min(n, len(kinds))] + [rng.choice(kinds) for _ in range(n - len(kinds))]
    arrows = {}
    for v in range(n):
        got = sources(v, words, m)
        if got is None: return None
        arrows |= got
    return Graph(words, arrows)
def ring():
    k, r = rng.randint(1, 4), rng.randint(2, 6)
    if not 3 <= k * r <= 18: return None
    shift = rng.choice([t for t in range(0, c, 2) if t * r % period == 0] or [0])
    base = [rng.choice(kinds) for _ in range(k)]; words = [later(base[i % k], shift * (i // k)) for i in range(k * r)]; arrows = {}
    # Sources close by, so that the pattern looks the same from every copy.
    for i in range(k):
        near = [(p, d) for d in range(-2 * k, 2 * k + 1) for p in (False, True) if (i + d - i) % (k * r) and (words[i], p, words[(i + d) % (k * r)]) in can]
        for n in moves(m):
            if not near: return None
            p, d = near.pop(rng.randrange(len(near)))
            for j in range(r): key = ((i + j * k), p, (i + j * k + d) % (k * r)); arrows[key] = arrows.get(key, 0) + n
    if any(sum(n for (v, _, _), n in arrows.items() if v == o) != m for o in range(k * r)): return None
    return Graph(words, arrows)
def changed(g):
    words, arrows, n = list(g.words), dict(g.arrows), len(g.words)
    for _ in range(rng.choice((1, 1, 2, 3))):
        edit = rng.choice(('source', 'source', 'add', 'goes', 'move', 'word'))
        if edit == 'source':
            v, p, s = key = rng.choice(list(arrows)); count = arrows.pop(key)
            some = [(q, o) for o in range(len(words)) for q in (False, True) if o != v and (words[v], q, words[o]) in can and (v, q, o) not in arrows]
            if not some: return None
            q, o = rng.choice(some); arrows[v, q, o] = count
        if edit == 'move':
            v = rng.randrange(len(words)); own = [k for k in arrows if k[0] == v]
            if len(own) < 2: continue
            a, b = rng.sample(own, 2); arrows[a] -= 1; arrows[b] += 1
            if not arrows[a]: del arrows[a]
        if edit == 'add':
            words.append(rng.choice(kinds)); got = sources(len(words) - 1, words, m)
            if got is None: return None
            arrows |= got; new = len(words) - 1
            # It takes over some arrows, or it would only be work.
            for _ in range(rng.randint(1, 3)):
                v, p, s = key = rng.choice([k for k in arrows if k[0] != new])
                if (words[v], p, words[new]) in can and (v, p, new) not in arrows: arrows[v, p, new] = arrows.pop(key)
        if edit in ('goes', 'word'):
            o = rng.randrange(len(words))
            if edit == 'goes':
                if len(words) < 4: return None
                words.pop(o); arrows = {k: a for k, a in arrows.items() if k[0] != o}
                name = lambda x: x - (x > o)
                lost = [(k, a) for k, a in arrows.items() if k[2] == o]
                arrows = {(name(v), p, name(s)): a for (v, p, s), a in arrows.items() if s != o}
                lost = [((name(v), p), a) for (v, p, s), a in lost]
            else:
                words[o] = rng.choice(kinds); lost = [((v, p), a) for (v, p, s), a in arrows.items() if o in (v, s) and (words[v], p, words[s]) not in can]
                arrows = {k: a for k, a in arrows.items() if not (o in (k[0], k[2]) and (words[k[0]], k[1], words[k[2]]) not in can)}
            for (v, _), a in lost:
                some = [(q, s) for s in range(len(words)) for q in (False, True) if s != v and (words[v], q, words[s]) in can and (v, q, s) not in arrows]
                if not some: return None
                q, s = rng.choice(some); arrows[v, q, s] = a
    return Graph(words, arrows)
target = int(os.environ.get('TARGET', 0))
def heavy(loads):
    # With a target it counts what is above it, or light segments that only come along would look like progress.
    if target: return sum(2 ** (l - target) - 1 for l in loads if l > target) + .02 * sum(loads) / len(loads)
    return math.log(sum(1.6 ** l for l in loads) / len(loads), 1.6)
def build(g, steps, name):
    with open(name + '.t', 'w') as f: f.write(g.text())
    try: o = subprocess.run([exe, 'build', '--timing', name + '.t', '--seed', str(rng.randrange(1 << 20)), '--steps', str(steps), '-o', name + '.flyer'], capture_output=True, text=True, timeout=60 + steps / 2000).stdout
    except subprocess.TimeoutExpired: o = ''
    got = re.search(r'loads \[(.*?)\], flies \(0', o)
    return [int(l) for l in got[1].split(',')] if got else None
def graph_of(file):
    lines = open(file).read().split('\n') if file.endswith('.t') else ask('timing', file)
    if any(l.startswith('dot') for l in lines): return None
    return Graph([l[5:] for l in lines if l.startswith('word')], {(int(a[1]), a[2] == 'pull', int(a[3])): int(a[4]) for a in map(str.split, lines) if a and a[0] == 'arrow'})

word = sys.argv[5] if what == 'check' else sys.argv[4]
c, m = len(word), word.count('1')
kinds = sorted({later(word, t) for t in range(0, c, 2)}); period = next(t for t in range(2, c + 1, 2) if later(word, t) == word)
can = possible(kinds)
def fresh():
    while True:
        g = rng.choice((small, ring, ring))()
        if g and g.whole(): return g

if what == 'check':
    def one(i):
        while True:
            g = fresh(); first = build(g, STEPS[0], f'{out}/c{i}')
            if first: break
        return [heavy(first)] + [heavy(l) if (l := build(g, s, f'{out}/c{i}')) else 99 for s in STEPS[:4] + STEPS[3:4]], len(g.words)
    with concurrent.futures.ThreadPoolExecutor(2) as pool: got = list(pool.map(one, range(int(sys.argv[4]))))
    rank = lambda x: [sorted(x).index(v) for v in x]
    def same(a, b): a, b = rank(a), rank(b); ma, mb = sum(a) / len(a), sum(b) / len(b); return sum((x - ma) * (y - mb) for x, y in zip(a, b)) / math.sqrt(sum((x - ma) ** 2 for x in a) * sum((y - mb) ** 2 for y in b))
    for g, n in got: print(n, 'segments', *[f'{x:.1f}' for x in g])
    last = [g[0][5] for g in got]
    for k, s in enumerate([STEPS[0]] + STEPS[:4]): print(f'{s} steps: rank correlation with another build of {STEPS[3]}: {same([g[0][k] for g in got], last):.2f}')
    sys.exit()

rungs, end = [[] for _ in STEPS], time.time() + float(what)   # per rung: [weight, graph, loads, promoted, how it came]
made, seen = collections.Counter(), set()
def new(g):
    if g.name() in seen: return False
    seen.add(g.name()); return True
files = [f for x in sys.argv[5:] for f in ([os.path.join(x, y) for y in os.listdir(x) if y.endswith(('.t', '.flyer'))] if os.path.isdir(x) else [x])]
starts = [g for g in map(graph_of, files) if g]; rng.shuffle(starts)
def job():
    for r in range(len(STEPS) - 2, -1, -1):
        done = sorted(rungs[r], key=lambda e: e[0])
        for e in done[:len(done) // 3]:
            if not e[3]: e[3] = True; return r + 1, e[1], e[4]
    while starts:
        g = starts.pop()
        if new(g): return 0, g, 'start'
    good = [e for r in range(len(STEPS)) for e in sorted(rungs[r], key=lambda e: e[0])[:4 if r else 2] if e[2]]
    while good and rng.random() < .6:
        g = changed(rng.choice(good)[1])
        if g and g.whole() and len(g.words) <= 24 and new(g): return 0, g, 'changed'
    while not new(g := fresh()): pass
    return 0, g, 'fresh'
def worker():
    while time.time() < end:
        with lock: r, g, how = job(); k = next(number)
        name = f'{out}/{os.getpid()}_{k}'; loads = build(g, STEPS[r], name)
        with lock:
            made[how, r] += 1; w = heavy(loads) if loads else math.inf
            if loads or r: rungs[r].append([w, g, loads, False, how])
            best = min((e[0] for e in rungs[r]), default=math.inf)
            if loads and r >= 3 and w <= best: print(f'{int(end - time.time())} s left, {STEPS[r]} steps, {how}: {w:.2f} {sorted(loads, reverse=True)} {name}', flush=True)
            if not loads or r < 3:
                for x in ('.t', '.flyer'):
                    if os.path.exists(name + x): os.remove(name + x)
with concurrent.futures.ThreadPoolExecutor(2) as pool:
    for f in [pool.submit(worker) for _ in range(2)]: f.result()
print(sorted(made.items()))
for r, all_ in enumerate(rungs):
    for e in sorted(all_, key=lambda e: e[0])[:3]: print(f'{STEPS[r]} steps ({len(all_)}): {e[0]:.2f} {sorted(e[2] or [], reverse=True)} {e[4]}', e[1].text().replace('word ', '').replace('arrow ', '').replace('\n', ';') if r > 2 else '')
