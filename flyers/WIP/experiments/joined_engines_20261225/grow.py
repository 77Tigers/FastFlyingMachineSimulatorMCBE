"""Climbs through graphs of two equal engines that grow together: grow.py run EXE LOG MINUTES STEPS SEED FLYER.. | show LOG
A graph is half a flyer: per segment who makes its moves, and whether that is one of its own copy or of the twin. The other half is the same with the copies exchanged, so the flyer may have half a turn of symmetry.
One change: a move (or all that one other segment makes) comes from somebody else who moves at the right time; or a segment that moves nobody goes; or one more that only helps comes. Every graph is built from nothing,
2 seeds at first and 6 if they look good. Its price is the mean number of blocks above 14 per copy, plus a tenth of its weight. LOG keeps every build, so a stopped climb goes on. The best flyers are beside the log.
All segments make their moves in a row (mmmmww, 12 ticks): a push comes from one that starts 4 ticks later, a pull of the last move from one that starts 8 ticks later (rows.rs). MOST=12 in the environment: only graphs whose loops of pushes make at most 12 moves per lap."""
import collections, json, math, os, random, re, statistics as st, subprocess, sys, tempfile, time
from concurrent.futures import ThreadPoolExecutor
LIMIT, CYCLE = 14, 12
def start(word): return next(t for t in range(CYCLE) if word[t] == '1' and word[t - 2] == '0')
# A graph: (starts, jobs) with jobs[v] = sorted ((kind, s, twin), moves)
def read(exe, flyer):
    """A flyer as half of a doubled one; if it is a double already (`half` says so by its name N.half) that is not looked for."""
    text = subprocess.run([exe, 'timing', flyer], capture_output=True, text=True).stdout.splitlines(); starts = [start(l.split()[1]) for l in text if l.startswith('word')]
    jobs = [{} for _ in starts]
    for p in map(str.split, text):
        if p[0] == 'arrow': jobs[int(p[1])][p[2], int(p[3]), 0] = int(p[4])
    return starts, jobs
def key(g): return json.dumps([g[0], [sorted([*k, m] for k, m in j.items()) for j in g[1]]])
def unkey(k): starts, jobs = json.loads(k); return starts, [{(a, b, c): m for a, b, c, m in j} for j in jobs]
def text(g):
    starts, jobs = g; n = len(starts); word = lambda s: ''.join('1' if (t - s) % CYCLE in (0, 2, 4, 6) else '0' for t in range(CYCLE))
    return ''.join(f'word {word(s)}\n' for s in starts * 2) + ''.join(f'arrow {v + n * c} {kind} {s + n * (c ^ twin)} {m}\n' for c in (0, 1) for v, j in enumerate(jobs) for (kind, s, twin), m in sorted(j.items()))
def loops(g):
    """(segments, moves that they make for anyone) for every group of segments that push each other in a circle, in the whole flyer."""
    n = len(g[0]); arrows = [(s + n * (c ^ twin), v + n * c, kind, m) for c in (0, 1) for v, j in enumerate(g[1]) for (kind, s, twin), m in j.items()]
    ahead = [{b for a, b, kind, _ in arrows if a == i and kind == 'push'} for i in range(2 * n)]; reach = []
    for i in range(2 * n):
        seen, walk = set(), [i]
        while walk:
            for b in ahead[walk.pop()] - seen: seen.add(b); walk.append(b)
        reach.append(seen)
    groups = {frozenset(j for j in range(2 * n) if j in reach[i] and i in reach[j]) for i in range(2 * n) if i in reach[i]}
    return [(len(group), sum(m for a, _, _, m in arrows if a in group)) for group in groups]
THINK = 10  # of so many changes the one with the best guess is built
MOST = float(os.environ.get('MOST', 99))  # so many moves may the loops make per lap (3 segments): 13 weigh 44 per lap, 12 weigh 42, and PL14 allows 42
def good(g):
    starts, jobs = g; n = len(starts); joined = {0}; walk = [0]
    if any(3 * moves > MOST * many for many, moves in loops(g)): return False
    if any(sum(j.values()) != 4 or sum(m for (k, _, _), m in j.items() if k == 'pull') > 1 for j in jobs): return False
    near = collections.defaultdict(set)
    for c in (0, 1):
        for v, j in enumerate(jobs):
            for _, s, twin in j: near[v + n * c].add(s + n * (c ^ twin)); near[s + n * (c ^ twin)].add(v + n * c)
    while walk:
        for b in near[walk.pop()] - joined: joined.add(b); walk.append(b)
    return len(joined) == 2 * n
def change(g, rng):
    for _ in range(100):
        starts, jobs = list(g[0]), [dict(j) for j in g[1]]; n = len(starts); kind = rng.random()
        if kind < .06:  # one that moves nobody goes
            idle = [i for i in range(n) if not any(s == i for j in jobs for _, s, _ in j)]
            if not idle or n < 6: continue
            i = rng.choice(idle); del starts[i], jobs[i]; jobs = [{(k, s - (s > i), t): m for (k, s, t), m in j.items()} for j in jobs]
        elif kind < .12:  # a new one, pushed by one there is; it pulls the last move of that or of another one
            s = rng.randrange(n); starts.append((starts[s] - 4) % CYCLE); jobs.append({('push', s, 0): 4})
            v = [i for i in range(n) if (starts[n] - starts[i]) % CYCLE == 8]
            if v:
                v = rng.choice(v); j = jobs[v]
                if not any(k == 'pull' for k, _, _ in j):
                    a = rng.choice(list(j)); j[a] -= 1; j = {k: m for k, m in j.items() if m}
                else: j = {(('pull', n, 0) if k[0] == 'pull' else k): m for k, m in j.items()}
                if not any(k == 'pull' for k, _, _ in j): j['pull', n, 0] = 1
                jobs[v] = j
        else:
            v = rng.randrange(n); j = jobs[v]; old = rng.choice(list(j)); many = j[old] if rng.random() < .5 else rng.randint(1, j[old])
            pull = many == 1 and rng.random() < .4; later = 8 if pull else 4
            who = [('pull' if pull else 'push', s, t) for s in range(n) for t in (0, 1) if (starts[s] - starts[v]) % CYCLE == later and ((('pull' if pull else 'push'), s, t) != old)]
            if not who: continue
            new = rng.choice(who); j[old] -= many; j[new] = j.get(new, 0) + many; jobs[v] = {k: m for k, m in j.items() if m}
        if good((starts, jobs)) and key((starts, jobs)) != key(g): return starts, jobs
    return None
def price(loads): return sum(max(0, l - LIMIT) for l in loads) / 2 + sum(loads) / 20 / (len(loads) / 18)
def estimate(exe, g):
    """What the constructor thinks of a graph, with the timing that is known: numbers that go with the price of its builds (rank correlation 0.84 over 101 graphs)."""
    lines = text(g).splitlines(); words = [l.split()[1] for l in lines if l.startswith('word')]
    ask = '\n'.join([f'graph {len(words)} 4 {CYCLE}', *(l for l in lines if l.startswith('arrow')), 'steps 100', 'prefer ' + ' '.join(words)]) + '\n'
    try: e = json.loads(subprocess.run([exe, 'estimate'], input=ask, capture_output=True, text=True, check=True).stdout)
    except (subprocess.CalledProcessError, json.JSONDecodeError): return None
    return [1, sum(e['loads']) / len(words), sum(max(0, l - LIMIT) for l in e['loads']) / len(words), sum(e['extra']) / len(words), e['expected'], max(n * 0 + m * 3 / n for n, m in loops(g))]
class Guess:
    """The price of a graph from its estimate, learned from all that was built. The estimates are kept beside the log."""
    def __init__(self, exe, log):
        self.exe, self.path = exe, log + '.estimates'; self.known = dict(map(json.loads, open(self.path))) if os.path.exists(self.path) else {}
    def ask(self, keys):
        new = [k for k in dict.fromkeys(keys) if k not in self.known]
        with ThreadPoolExecutor(4) as pool:
            for k, e in zip(new, pool.map(lambda k: estimate(self.exe, unkey(k)), new)): self.known[k] = e; open(self.path, 'a').write(json.dumps([k, e]) + '\n')
        return [self.known[k] for k in keys]
    def best(self, keys, rows):
        import numpy as np
        old = [k for k in rows if self.known.get(k)]; X = np.array([self.known[k] for k in old], float); y = np.array([st.mean(map(price, rows[k])) for k in old]); mean = X.mean(0); mean[0] = 0
        w = np.linalg.solve((X - mean).T @ (X - mean) + .3 * np.eye(X.shape[1]), (X - mean).T @ y); got = [(float((np.array(e) - mean) @ w), k) for k, e in zip(keys, self.ask(keys)) if e]
        return min(got)[1] if got else None
def table(log):
    rows = collections.defaultdict(list)
    if os.path.exists(log):
        for r in map(json.loads, open(log)):
            if r['loads']: rows[r['graph']].append(r['loads'])
    return rows
def show(log):
    rows = table(log); print(len(rows), 'graphs,', sum(map(len, rows.values())), 'builds')
    for k, L in sorted(rows.items(), key=lambda r: st.mean(map(price, r[1])) + (len(r[1]) < 6))[:12]:
        best = min(L, key=price); print(f'{[f"{m * 3 / n:.0f}" for n, m in loops(unkey(k))]} {st.mean(sum(max(0, x - LIMIT) for x in l) / 2 for l in L):.2f} above per copy, least {min(sum(max(0, x - LIMIT) for x in l) / 2 for l in L)}, weight {st.mean(sum(l) / 2 for l in L):.1f}, {len(L)} builds, {len(best) // 2} segments | {sorted(best, reverse=True)}')
def run():
    exe, log, minutes, steps, seed = os.path.abspath(sys.argv[2]), sys.argv[3], float(sys.argv[4]), int(sys.argv[5]), int(sys.argv[6]); rng = random.Random(seed); end = time.time() + 60 * minutes; rows = table(log)
    guess = Guess(exe, log)
    least = min((price(l) for L in rows.values() for l in L), default=99); top = min((sum(max(0, x - LIMIT) for x in l) for L in rows.values() for l in L), default=99)
    def build(g, seeds):
        nonlocal least, top
        k = key(g); d = os.path.dirname(os.path.abspath(log)); path = os.path.join(d, f'now{seed}.t'); open(path, 'w').write(text(g))
        def one(s):
            out = os.path.join(d, f'now{seed}_{s}.flyer'); said = subprocess.run([exe, 'build', '--timing', path, '--steps', str(steps * 2 * len(g[0]) // 18), '--seed', str(s), '-o', out], capture_output=True, text=True).stdout
            m = re.search(r'loads \[(.*?)\]', said); return s, out, [int(x) for x in m[1].split(',')] if m and '(0 problems)' in said else None
        with ThreadPoolExecutor(2) as pool:
            for s, out, loads in pool.map(one, seeds):
                open(log, 'a').write(json.dumps(dict(graph=k, seed=s, loads=loads)) + '\n')
                if not loads: continue
                rows[k].append(loads); over = sum(max(0, x - LIMIT) for x in loads)
                if over < top or over == top and price(loads) < least or over <= 3:
                    name = os.path.join(d, f'over{over}_weight{sum(loads)}_{len(loads)}_{abs(hash(k)) % 9999}_{s}.flyer'); os.replace(out, name)
                if over < top: top = over; print(f'{time.strftime("%H:%M")} {over} above 14 in all: {sorted(loads, reverse=True)} {os.path.basename(name)}', flush=True)
                least = min(least, price(loads))
    first = [read(exe, f) for f in sys.argv[7:]]
    for g in first:  # the doubles that come of one loop out of two: all moves of one arrow by the twin
        for v, j in enumerate(g[1]):
            for a in j:
                if time.time() > end: return
                jobs = [dict(x) for x in g[1]]; m = jobs[v].pop(a); jobs[v][a[0], a[1], 1] = m; new = (g[0], jobs)
                if good(new) and len(rows.get(key(new), [])) < 2: build(new, [1, 2])
    for k in [key((g[0], g[1])) for g in first]:  # and from there on by changes only, however far away the first graph that is allowed
        for _ in range(12):
            new = change(unkey(k), rng) if time.time() < end else None
            if new and key(new) not in rows: build(new, [1, 2])
    mean = lambda k: st.mean(map(price, rows[k])) + 1.5 / len(rows[k]); tried = collections.Counter()
    while time.time() < end:
        pool = sorted((k for k in rows if rows[k] and good(unkey(k))), key=lambda k: mean(k) + .15 * tried[k])[:8]
        if len(rows[pool[0]]) < 6: build(unkey(pool[0]), range(len(rows[pool[0]]) + 1, 7)); continue
        k = rng.choice(pool[:4] if rng.random() < .7 else pool); tried[k] += 1; news = set()
        for _ in range(THINK):
            new = change(unkey(k), rng)
            for _ in range(2):
                if new and rng.random() < .35: new = change(new, rng) or new
            if new and key(new) not in rows: news.add(key(new))
        if len(guess.known) < 40: guess.ask([k for k in list(rows)[-120:]])
        k = guess.best(sorted(news), rows) if news else None
        if k: build(unkey(k), [1, 2])
if __name__ == '__main__': run() if sys.argv[1] == 'run' else show(sys.argv[2])
