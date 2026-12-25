"""What does a graph weigh on paper? The solver places every piston along x, picks how it moves and who carries it at each of its moves, and adds up per segment: how far its blocks are apart and how many pistons it has at its busiest moment.
paper.py EXE check FLYER|TIMING..            for graphs that are there, beside what they really weigh
paper.py EXE find OUT SECONDS STEPS SEED SEGMENTS [WORDS]   lets the solver choose the graph as well (random words, and WORDS like A0,A2,K4), then builds the lightest ones
A partner and a pull cost blocks sideways (sideways.py): `find` counts those too. Even ticks, 4 moves in 12. The weight on paper: 4 blocks that are moved (3 if one takes a push and a pull), the planes between its first and last block that have none of those, POWER blocks of power, and the pistons."""
import sys, os, re, json, random, subprocess, time, collections, functools, itertools
from concurrent.futures import ThreadPoolExecutor, ProcessPoolExecutor
from ortools.sat.python import cp_model
exe = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else ''; C = 12; POWER = 2; FAR = 9
PARTNER, PULL = 3, 3  # quarters of a block: what a partner costs each of both, and a pull the one that is pulled. Out of sideways.py: about 1.5 per arrow and 1.3 per pull
base = {'A': (0, 1, 2, 3), 'K': (0, 1, 2, 4), 'G': (0, 1, 3, 4)}
word = lambda b, k: ''.join('10' if (s - k) % 6 in base[b] else '00' for s in range(6))
NAMES = {}
for b in base:
    for k in range(6): NAMES.setdefault(word(b, k), f'{b}{k}')
# costs that learn.py found, in hundredths of a block for the whole graph: for a move by its kind, for a partner by its kind, for a plane of reach and for a piston at the busiest moment
LEARNED = json.load(open(os.environ['LEARNED'])) if os.environ.get('LEARNED') else None
def turned(w, k): return w[k:] + w[:k]
@functools.lru_cache(None)
def key(v, s, kind=None, t=0):
    """The kind of a partner (or of a move at tick t): the same for all that are only turned in time."""
    return min(' '.join([turned(v, k), turned(s, k)] + ([kind, str((t - k) % C)] if kind else [])) for k in range(0, C, 2) if turned(v, k) == min(turned(v, i) for i in range(0, C, 2)))
def made(w, t): return t // C * w.count('1') + w[:t % C].count('1')
@functools.lru_cache(None)
def options(v, s):
    """All ways in which a piston brought by a segment with word s makes a move of one with word v: (tick, kind, contact, carriers). Places are x at tick 0 of the segment, counted from where the piston is when it fires.
    carriers: per tick at which it moves, the places where v or s could have glue for that."""
    out = set(); said = subprocess.run([exe, 'behaviours', v, *([s] if s != v else [])], capture_output=True, text=True).stdout
    for m in re.finditer(r'^0 +(\d+) (push|pull): fires (\d+)( \(\+\d+\))?, moves (\d+)$', said, re.M):
        t, kind, fire, moves = int(m[1]), m[2], int(m[3]), m[5]; hold = int(m[4][3:-1]) if m[4] else 0
        if hold: continue
        # f: the tick of the fire on a clock that begins with it
        at = lambda k: sum(moves[(fire + i) % C] == '1' for i in range(k)); hit = 2 if kind == 'pull' else 0
        place = lambda w, k, x: x - (made(w, fire + k) - 0)
        contact = place(v, hit, at(hit) + (-2 if kind == 'pull' else 1)); ticks = []; brought = False
        for k in range(C):
            if moves[(fire + k) % C] != '1': continue
            by = []; x = at(k)
            if v[(fire + k) % C] == '1': by.append(('v', place(v, k, x)))
            if s[(fire + k) % C] == '1': by.append(('s', place(s, k, x)))
            if not by: break
            ticks.append(((fire + k) % C, tuple(by)))
        else:
            if any(w == 's' for _, by in ticks for w, _ in by): out.add((t, kind, contact, tuple(ticks)))
    return sorted(out)
def solve(words, arrows=None, seconds=10, workers=1, seed=0, limit=14, gives=8, wild=None, hub=None):
    """arrows: (victim, kind, source, count). None: any graph in which everything hangs together. hub: (jobs, pulls, partners): segment 0 does so many jobs at least, so many of them pulls, for so many
    others. Returns what each segment weighs on paper as (planes without a contact, pistons), and the arrows."""
    n = len(words); rng = random.Random(seed); M = cp_model.CpModel(); span = [(M.new_int_var(-3 * FAR, 3 * FAR, ''), M.new_int_var(-3 * FAR, 3 * FAR, '')) for _ in range(n)]; ride = collections.defaultdict(list); use = {}; spots = collections.defaultdict(list); shares = collections.defaultdict(list); step = collections.defaultdict(list)
    may = {(v, k, s): c for v, k, s, c in arrows} if arrows is not None else None
    for v in range(n):
        for t in (t for t in range(C) if words[v][t] == '1'):
            X = M.new_int_var(-2 * FAR, 2 * FAR, ''); some = []
            for s in range(n):
                if s == v: continue
                for tick, kind, contact, ticks in options(words[v], words[s]):
                    if tick != t or may is not None and (v, kind, s) not in may: continue
                    b = M.new_bool_var(''); some.append(b); step[key(words[v], words[s], kind, t)].append(b); use.setdefault((v, kind, s), []).append(b); con = M.new_int_var(-3 * FAR, 3 * FAR, ''); M.add(con == X + contact).only_enforce_if(b)
                    M.add(span[v][0] <= X + contact).only_enforce_if(b); M.add(span[v][1] >= X + contact).only_enforce_if(b); spots[v].append((b, kind, con)); brought = []
                    for q, by in ticks:
                        # its own contact carries it for nothing when that is right in front of it or behind it
                        ways = []
                        for who, x in by:
                            z = v if who == 'v' else s; c = b if len(by) == 1 else M.new_bool_var(''); ways.append(c); ride[z, q].append(c)
                            if who == 'v' and abs(x - contact) == 1: continue
                            M.add(span[z][0] <= X + x).only_enforce_if(c); M.add(span[z][1] >= X + x).only_enforce_if(c)
                            if who == 's': brought.append(c)
                        if len(by) > 1: M.add(sum(ways) == b)
                    if brought: M.add(sum(brought) >= 1).only_enforce_if(b)
            if not some: return None
            M.add_exactly_one(some)
    if may is not None:
        for a, c in may.items(): M.add(sum(use.get(a, [])) == c)
    else:
        for s in range(n): mine = [b for (v, _, x), bs in use.items() if x == s for b in bs]; M.add(sum(mine) >= 1); M.add(sum(mine) <= gives)
        if hub:
            mine = {(v, k): bs for (v, k, x), bs in use.items() if x == 0}; M.add(sum(b for bs in mine.values() for b in bs) >= hub[0]); M.add(sum(b for (_, k), bs in mine.items() if k == 'pull' for b in bs) >= hub[1]); some = []
            for v in range(1, n): a = M.new_bool_var(''); M.add(a <= sum(b for (w, _), bs in mine.items() if w == v for b in bs)); some.append(a)
            M.add(sum(some) >= hub[2])
        for back in (0, 1):
            flow = collections.defaultdict(list)
            for s, v in {(s, v) for v, _, s in use}:
                f = M.new_int_var(0, n, ''); M.add(f <= n * sum(b for (w, _, x), bs in use.items() if (x, w) == (s, v) for b in bs)); a, z = (v, s) if back else (s, v); flow[z].append(f); flow[a].append(-f)
            for x in range(n): M.add(sum(flow[x]) == (1 if x else 1 - n))
    load, bar, most = [], [], []
    for s in range(n):
        b = M.new_int_var(0, 3 * FAR, ''); M.add(b >= span[s][1] - span[s][0]); bar.append(b); p = M.new_int_var(0, 20, '')
        for q in range(C):
            if ride[s, q]: M.add(p >= sum(ride[s, q]))
        most.append(p); load.append(4 + b + POWER + p)
    side = [0] * n
    if may is None:
        for (v, k, s), bs in use.items():
            a = M.new_bool_var(''); M.add_max_equality(a, bs)
            for x in (v, s): side[x] = side[x] + PARTNER * a
            if k == 'pull': side[v] = side[v] + PULL * sum(bs)
    over = [M.new_int_var(0, 240, '') for _ in range(n)]
    for o, l, x in zip(over, load, side): M.add(o >= 4 * l + x - 4 * limit)
    M.minimize(20 * sum(over) + 2 * (4 * sum(load) + sum(side)) + (sum(rng.randrange(8) * b for bs in use.values() for b in bs) if may is None else 0)); S = cp_model.CpSolver(); S.parameters.num_workers = workers; S.parameters.max_time_in_seconds = seconds; S.parameters.random_seed = seed
    if LEARNED and may is None:
        cost = lambda k: LEARNED['cost'].get(k, LEARNED['new']); partner = []
        for (v, k, s) in use:
            a = M.new_bool_var(''); M.add_max_equality(a, use[v, k, s]); partner.append(cost(key(words[v], words[s]) + ' ' + k) * a)
        M.minimize(n * 0 + sum(cost(k) * sum(bs) for k, bs in step.items()) + sum(partner) + LEARNED['cost']['reach'] * sum(bar) + LEARNED['cost']['pistons'] * sum(most) + 60 * sum(over) + sum(rng.randrange(wild or LEARNED['wild']) * b for bs in use.values() for b in bs))
    st = S.solve(M)
    if st not in (cp_model.OPTIMAL, cp_model.FEASIBLE): return None
    made_ = [(v, k, s, sum(S.value(b) for b in bs)) for (v, k, s), bs in sorted(use.items())]
    return [(S.value(b), S.value(p)) for b, p in zip(bar, most)], [a for a in made_ if a[3]], st == cp_model.OPTIMAL, S.objective_value / 8 / n
def graph_of(f):
    t = open(f).read() if f.endswith('.t') else subprocess.run([exe, 'timing', f], capture_output=True, text=True).stdout
    return re.findall(r'^word (\d+)', t, re.M), [(int(v), k, int(s), int(c)) for v, k, s, c in re.findall(r'^arrow (\d+) (push|pull) (\d+) (\d+)$', t, re.M)]
def check(f):
    words, arrows = graph_of(f); got = solve(words, arrows, 20, 2); real = [(int(g) + int(p), int(q)) for g, p, q in re.findall(r'= (\d+) glue \+ (\d+) power \+ (\d+) pistons', subprocess.run([exe, 'pistons', f], capture_output=True, text=True).stdout)] if f.endswith('.flyer') else []
    if not got: return f'{os.path.basename(f)[:-6]:34} no answer'
    paper = [4 + b + POWER + p for b, p in got[0]]; return f'{os.path.basename(f)[:-6]:34} paper {sum(paper) / len(paper):.1f} {paper} reach {[b for b, _ in got[0]]} pistons {[p for _, p in got[0]]} | real {sum(map(sum, real)) / max(1, len(real)):.1f} {[a + b for a, b in real]}' + ('' if got[2] else ' (not the least yet)')
if __name__ == '__main__':
    if sys.argv[2] == 'check':
        with ThreadPoolExecutor(6) as pool:
            for line in pool.map(check, sys.argv[3:]): print(line, flush=True)

    else:
        out, seconds, steps, seed = sys.argv[3], *map(int, sys.argv[4:7]); sizes = list(map(int, sys.argv[7].split(','))); given = sys.argv[8].split(',') if sys.argv[8:] else []; think, share = float(os.environ.get('THINK', 12)), float(os.environ.get('SHARE', 0.55)); os.makedirs(out, exist_ok=True); began = time.time(); inv = {v: k for k, v in NAMES.items()}
        rng = random.Random(seed); sets = [[inv[g] for g in given if g != 'all'] + [rng.choice(sorted(NAMES)) for _ in range(rng.choice(sizes) - len(given))] for _ in range(100000)]; done = {}
        if given == ['all']:
            # every set of words once: the clock may start anywhere
            sets = sorted({min(tuple(sorted(turned(w, k) for w in ws)) for k in range(0, C, 2)) for ws in itertools.combinations_with_replacement(sorted(NAMES), sizes[0])}); rng.shuffle(sets); sets = [list(ws) for ws in sets if all(any(x != v and options(v, x) for x in ws) for v in ws)]; print(len(sets), 'sets of words', flush=True)
        with ThreadPoolExecutor(12) as pool: list(pool.map(lambda p: options(*p), itertools.product(NAMES, NAMES)))
        def write(j):
            if time.time() > began + share * seconds: return None
            got = solve(sets[j], None, think, 1, seed * 1000 + j, limit=int(os.environ.get('LIMIT', 16))); return got and (got[3], j, sets[j], got[1], got[0])
        with ThreadPoolExecutor(14) as pool: found = [g for g in pool.map(write, range(len(sets))) if g]
        found.sort(key=lambda g: g[0]); rows = []; json.dump(found, open(out + '/found.json', 'w'))
        def build(g):
            if time.time() > began + seconds: return None
            cost, j, words, arrows, seg = g; p = f'{out}/{seed}_{j}'; open(p + '.t', 'w').write('\n'.join(['word ' + w for w in words] + [f'arrow {v} {k} {s} {c}' for v, k, s, c in arrows]) + '\n')
            m = re.search(r'loads \[(.*?)\]', subprocess.run([exe, 'build', '--timing', p + '.t', '--steps', str(steps), '--seed', '1', '-o', p + '.flyer'], capture_output=True, text=True).stdout); loads = list(map(int, m[1].split(', '))) if m else None
            return dict(name=f'{seed}_{j}', cost=cost, words=words, arrows=arrows, paper=seg, loads=loads)
        with ThreadPoolExecutor(9) as pool, open(out + '/log.jsonl', 'a') as log:
            for r in pool.map(build, found):
                if r: rows.append(r); log.write(json.dumps(r) + '\n')
        good = sorted((r for r in rows if r['loads']), key=lambda r: sum(r['loads']) / len(r['loads'])); print(len(found), 'graphs written,', len(rows), 'tried,', len(good), 'built')
        for r in good[:12]: print(f"{sum(r['loads']) / len(r['loads']):.1f} (paper {r['cost']:.1f})", r['name'], ' '.join(NAMES[w] for w in r['words']), r['loads'], '|', ' '.join(f"{s}{'p' if k == 'push' else 'l'}{v}{'x' + str(c) if c > 1 else ''}" for v, k, s, c in r['arrows']))
