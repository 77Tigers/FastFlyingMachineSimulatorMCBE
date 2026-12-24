"""Changes graphs of several copies in a round, builds each one briefly and goes on with the light ones.
evolve.py EXE OUT SECONDS SEED COPIES GRAPHS.. [--steps N] [--from REGEX]     GRAPHS: files with graph lines, one copy each (`name*4:`), see run.py and words.py.
--usual: how often a new word is one of A, K, G (or B, C) instead of any; --words: where the tables of all_words.py are.
Every try is a line in OUT/tries.jsonl; the best ones are printed as graph lines with what they weigh.
A graph is, per segment, its word and who makes each of its moves: (segment, copy further, push or pull). What can make which move comes from
all_words.py, so nearly every graph can be built."""
import argparse, json, math, os, random, re, subprocess, threading, time
from words import text
from concurrent.futures import ThreadPoolExecutor
p = argparse.ArgumentParser(); [p.add_argument(a) for a in ('exe', 'out')]; p.add_argument('secs', type=float); p.add_argument('seed', type=int); p.add_argument('copies', type=int)
p.add_argument('graphs', nargs='+'); p.add_argument('--steps', type=int, default=15000); p.add_argument('--usual', type=float, default=0.5); p.add_argument('--words', default='.'); p.add_argument('--from', dest='only', default=''); a = p.parse_args()
os.makedirs(a.out, exist_ok=True); rnd = random.Random(a.seed); end = time.time() + a.secs
lines = [l.split('#')[0].strip() for f in a.graphs for l in open(f)]
lines = [l for l in lines if l and re.search(a.only, l.split(':')[0])]
C = len(text(lines[0].split(':')[1].split()[0])); MOVES = text(lines[0].split(':')[1].split()[0]).count('1')
slots = lambda w: [t for t in range(C) if w[t] == '1']
# who can make which move of whom, without shoving, from all_words.py
CAN = {}
for v, x, t, got in json.load(open(f'{a.words}/words_{C}_{MOVES}.json')):
    for by in range(C): CAN[text(f'{v}+{by}'), text(f'{x}+{t + by}')] = {((s + by) % C, k == 'pull') for s, k in got}
WORDS = sorted({w for pair in CAN for w in pair})
class Table(dict):
    def __missing__(self, k): return set()
CAN = Table(CAN)
short = {text(f'{k}{i}'): f'{k}{i}' for k in ('BC' if C == 10 else 'AKG') for i in range(3 if k == 'G' else C // 2)}
usual = lambda: rnd.choice(list(short)) if rnd.random() < a.usual else rnd.choice(WORDS)

def read(l):
    """The counts of a graph line, as moves: any way to share them out that is possible."""
    name, ws, ar = [x.strip() for x in l.split(':')]; ws = [text(w) for w in ws.split()]; g = []
    for v, arrows in enumerate(ar.split('/')):
        jobs = []
        for x in arrows.split():
            m = re.match(r'(\d+)([<>]?)([pl])(\d+)', x)
            if not m: return None  # the builder would choose how many
            jobs += [(int(m[1]), {'<': -1, '>': 1, '': 0}[m[2]], m[3] == 'l')] * int(m[4])
        left, own = slots(ws[v]), {}
        def fill(i):
            if i == len(jobs): return True
            for s in left:
                if s not in own and (s, jobs[i][2]) in CAN[ws[v], ws[jobs[i][0]]]:
                    own[s] = jobs[i]
                    if fill(i + 1): return True
                    del own[s]
            return False
        if not fill(0): return None
        g.append((ws[v], own))
    return g
def line(name, g):
    out = []
    for w, own in g:
        count = {}
        for j in own.values(): count[j] = count.get(j, 0) + 1
        out.append(' '.join(f"{s}{'<>'[c > 0] if c else ''}{'l' if l else 'p'}{n}" for (s, c, l), n in sorted(count.items())))
    return f"{name}*{a.copies}: {' '.join(short.get(w, w) for w, _ in g)} : {' / '.join(out)}"
def timing(g):
    n, out = len(g), [f'word {w}' for _ in range(a.copies) for w, _ in g]
    for c in range(a.copies):
        for v, (_, own) in enumerate(g):
            count = {}
            for s, d, l in own.values(): k = (s + n * ((c + d) % a.copies), l); count[k] = count.get(k, 0) + 1
            if any(s == v + n * c for s, _ in count): return None
            out += [f"arrow {v + n * c} {'pull' if l else 'push'} {s} {m}" for (s, l), m in sorted(count.items())]
    return '\n'.join(out) + '\n'
def near(g, v):
    """Segments with a link to v or to one of those, and v's own."""
    link = lambda x: {j[0] for j in g[x][1].values()} | {i for i, (_, own) in enumerate(g) if any(j[0] == x for j in own.values())}
    one = link(v); return sorted(one | {y for x in one for y in link(x)})
def job(g, v, s, among=None):
    """Somebody who can make the move of v in slot s."""
    can = [(x, d, l) for x in (among or range(len(g))) for d in ((0,) if a.copies == 1 else (0, 0, 0, 1, -1)) for l in (False, True) if (s, l) in CAN[g[v][0], g[x][0]] and (x, d) != (v, 0)]
    return rnd.choice(can) if can else None
def change(g):
    g = [(w, dict(own)) for w, own in g]; n = len(g); v = rnd.randrange(n); how = rnd.random()
    if how < 0.45:  # somebody else makes a move
        s = rnd.choice(list(g[v][1])); j = job(g, v, s, near(g, v) if rnd.random() < 0.7 else None)
        if not j: return None
        old = g[v][1][s]; g[v][1][s] = j
        if rnd.random() < 0.5:  # and all moves of the old one
            for t in list(g[v][1]):
                if g[v][1][t] == old and (t, j[2]) in CAN[g[v][0], g[j[0]][0]]: g[v][1][t] = j
    elif how < 0.55 and a.copies > 1:  # the same one, of another copy
        s = rnd.choice(list(g[v][1])); old = g[v][1][s]; j = (old[0], rnd.choice([d for d in (-1, 0, 1) if d != old[1] and (old[0], d) != (v, 0)]), old[2])
        for t in g[v][1]:
            if g[v][1][t] == old: g[v][1][t] = j
    elif how < 0.72:  # a new one, that takes over a job
        s = rnd.choice(list(g[v][1])); can = [w for w in WORDS if any((s, l) in CAN[g[v][0], w] for l in (False, True))]; some = [w for w in can if w in short]
        w = rnd.choice(some if some and rnd.random() < a.usual else can); g.append((w, {}))
        own = near(g, v) + [v]
        for t in slots(w):
            j = job(g, n, t, own) or job(g, n, t)
            if not j: return None
            g[n][1][t] = j
        first = rnd.choice(list(g[n][1].values()))  # mostly one or two bring all its moves
        for t in slots(w):
            if rnd.random() < 0.8 and (t, first[2]) in CAN[w, g[first[0]][0]]: g[n][1][t] = first
        g[v][1][s] = (n, 0, rnd.choice([l for l in (False, True) if (s, l) in CAN[g[v][0], w]]))
    elif how < 0.88:  # it goes, others take over
        if n < 4: return None
        for i, (w, own) in enumerate(g):
            if i == v: continue
            for t, j in own.items():
                if j[0] == v:
                    j = job(g, i, t, [x for x in near(g, v) + near(g, i) if x != v]) or job(g, i, t, [x for x in range(n) if x != v])
                    if not j: return None
                    own[t] = j
        g = [(w, {t: (j[0] - (j[0] > v), *j[1:]) for t, j in own.items()}) for i, (w, own) in enumerate(g) if i != v]
    else:  # another word
        w = usual(); old = g[v][1]; g[v] = (w, {})
        for t in slots(w):
            j = old.get(t); j = j if j and (t, j[2]) in CAN[w, g[j[0]][0]] else job(g, v, t, near(g, v) or None) or job(g, v, t)
            if not j: return None
            g[v][1][t] = j
        for i, (x, own) in enumerate(g):
            for t, j in own.items():
                if j[0] == v and (t, j[2]) not in CAN[x, w]:
                    k = job(g, i, t, near(g, i)) or job(g, i, t)
                    if not k: return None
                    own[t] = k
    return g
def key(g): return json.dumps([(w, sorted(own.items())) for w, own in g])
def worth(loads):
    """The PL, and after the point how many are close to it. Lower is better."""
    return math.log(sum(2.5 ** x for x in loads) / a.copies, 2.5)
pool, seen, lock, count = [], {}, threading.Lock(), [0]
log = open(f'{a.out}/tries.jsonl', 'a')
def build(g, steps, name):
    t = timing(g)
    if not t: return None
    with open(f'{a.out}/{name}.t', 'w') as f: f.write(t)
    try: o = subprocess.run([a.exe, 'build', '--timing', f'{a.out}/{name}.t', '--steps', str(steps), '--seed', '1', '-o', f'{a.out}/{name}.flyer'], capture_output=True, text=True, timeout=90).stdout
    except subprocess.TimeoutExpired: return None
    m = re.search(r'loads \[(.*?)\], flies', o)
    if not m: os.remove(f'{a.out}/{name}.t'); return None
    return list(map(int, m[1].split(',')))
def one(g, parent):
    with lock:
        k = key(g)
        if k in seen: return
        seen[k] = 1; count[0] += 1; name = f'g{a.seed}_{count[0]}'
    loads = build(g, a.steps, name)
    if not loads: return
    e = worth(loads)
    with lock: good = len(pool) < 8 or e < sorted(x['e'] for x in pool)[7]
    if good:  # is it really this light, or could it be lighter
        more = build(g, a.steps * 4, name)
        if more: loads, e = more, min(e, worth(more))
    size = len(g); r = dict(name=name, e=e, pl=max(loads), loads=loads[:size], g=g, parent=parent, line=line(name, g))
    with lock:
        pool.append(r); pool.sort(key=lambda x: x['e']); gone = pool[KEEP:]; del pool[KEEP:]
        for x in gone:
            for kind in ('t', 'flyer'):
                try: os.remove(f"{a.out}/{x['name']}.{kind}")
                except OSError: pass
        log.write(json.dumps({k: v for k, v in r.items() if k != 'g'}) + '\n'); log.flush()
KEEP = 40
starts = [g for g in map(read, lines) if g]
print(len(starts), 'of', len(lines), 'graphs to start with', flush=True)
def work(i):
    while time.time() < end:
        with lock:
            g = parent = None
            if starts: g = starts.pop(0)
            elif pool:
                x = min(rnd.sample(pool, min(4, len(pool))), key=lambda x: x['e'] + 0.05 * x.get('tried', 0)); x['tried'] = x.get('tried', 0) + 1; parent = x['name']
                g = x['g']
                for _ in range(1 + (rnd.random() < 0.35)): g = g and next(filter(None, (change(g) for _ in range(20))), None)
        if g: one(g, parent)
        elif not pool: time.sleep(1)
with ThreadPoolExecutor(3) as t: list(t.map(work, range(3)))
print(count[0], 'tries')
for x in pool[:12]: print(f"{x['e']:.2f} PL{x['pl']} {x['loads']}  {x['line']}")
