"""Random small cores at 3.33 bps: cores.py EXE OUT SECONDS STEPS SEED SEGMENTS [MOST] [PULLS PUSHES [GIVES noloop]]   Every segment is moved four times, each time by one that can, in a loop that takes in all segments.
Works out how evenly the pistons can be spread (riders_bound.py), leaves out those with more than MOST pistons on a segment, and builds the rest. A line of JSON per graph in OUT/log.jsonl.
PULLS PUSHES: segment 0 is pulled so many times at least, and makes so many pushes and pulls for others at most.
GIVES: no segment makes more than so many. noloop: no loop of pushes only, as somebody in it has to reach back all the way."""
import sys, os, re, json, random, subprocess, time, collections
from concurrent.futures import ThreadPoolExecutor, ProcessPoolExecutor
import riders_bound as R
exe, out, seconds, steps, seed = os.path.abspath(sys.argv[1]), sys.argv[2], int(sys.argv[3]), sys.argv[4], int(sys.argv[5]); sizes = list(map(int, sys.argv[6].split(','))); most = int(sys.argv[7]) if sys.argv[7:] else 99; pulls, gives = map(int, sys.argv[8:10]) if sys.argv[9:] else (0, 99); each = int(sys.argv[10]) if sys.argv[10:] else 99; noloop = sys.argv[11:] == ['noloop']
R.exe = exe; base = {'A': (0, 1, 2, 3), 'K': (0, 1, 2, 4), 'G': (0, 1, 3, 4)}
word = lambda b, k: ''.join('10' if (s - k) % 6 in base[b] else '00' for s in range(6))
WORDS = sorted({word(b, k) for b in base for k in range(6)})
def table(pair):
    """What a segment that moves like the second one can do for one that moves like the first: the kind and the tick."""
    if pair[0] == pair[1]: return pair, []
    said = subprocess.run([exe, 'behaviours', *pair], capture_output=True, text=True).stdout
    return pair, sorted({(m[2], int(m[1])) for m in re.finditer(r'^0 +(\d+) (push|pull): (?!.*shoves)', said, re.M)})
def closed(n, pairs):
    def reach(s, on):
        seen, todo = {s}, [s]
        while todo:
            a = todo.pop()
            for x, y in on:
                if x == a and y not in seen: seen.add(y); todo.append(y)
        return seen
    return len(reach(0, pairs)) == n and len(reach(0, [(y, x) for x, y in pairs])) == n
def one(rng, does):
    n = rng.choice(sizes); words = [word(rng.choice('AAKG'), 0)] + [rng.choice(WORDS) for _ in range(n - 1)]; arrows = collections.Counter()
    rank = rng.sample(range(n), n)
    for v in range(n):
        few = rng.randint(1, n - 1); by = rng.sample([s for s in range(n) if s != v], few)
        for t in (t for t, b in enumerate(words[v]) if b == '1'):
            can = [(k, s) for s in by for k, at in does[words[v], words[s]] if at == t and not (noloop and k == 'push' and rank[s] > rank[v])]
            if not can: return None
            arrows[(v, *rng.choice(can))] += 1
    arrows = [(v, k, s, c) for (v, k, s), c in sorted(arrows.items())]
    if sum(c for v, k, _, c in arrows if (v, k) == (0, 'pull')) < pulls or sum(c for *_, s, c in arrows if s == 0) > gives: return None
    if max(sum(c for *_, s, c in arrows if s == x) for x in range(n)) > each: return None
    return (words, arrows) if closed(n, {(s, v) for v, k, s, c in arrows}) else None
def rate(graph): return graph, R.bound(*graph, 3)
def build(i, graph, bound):
    words, arrows = graph; p = f'{out}/{seed}_{i}'; open(p + '.t', 'w').write('\n'.join(['word ' + w for w in words] + [f'arrow {v} {k} {s} {c}' for v, k, s, c in arrows]) + '\n')
    try: said = subprocess.run([exe, 'build', '--timing', p + '.t', '--steps', steps, '--seed', '1', '-o', p + '.flyer'], capture_output=True, text=True, timeout=60).stdout
    except subprocess.TimeoutExpired: said = ''
    m = re.search(r'loads \[(.*?)\]', said); loads = list(map(int, m[1].split(', '))) if m else None
    return dict(name=f'{seed}_{i}', words=words, arrows=arrows, riders=bound, loads=loads)
if __name__ == '__main__':
    os.makedirs(out, exist_ok=True); end = time.time() + seconds; rng = random.Random(seed); count = collections.Counter()
    with ThreadPoolExecutor(12) as pool: does = dict(pool.map(table, [(a, b) for a in WORDS for b in WORDS]))
    print(f'table {time.time() - end + seconds:.0f} s', flush=True); got = []
    with ProcessPoolExecutor(8) as rates, ThreadPoolExecutor(8) as pool, open(f'{out}/log.jsonl', 'a') as log:
        i = 0
        while time.time() < end:
            some = []
            while len(some) < 64:
                count['drawn'] += 1; g = one(rng, does)
                if g: some.append(g)
            good = [(g, b) for g, b in rates.map(rate, some) if b]; count['rated'] += len(some); count['possible'] += len(good); good = [(g, b) for g, b in good if max(b) <= most]
            for r in pool.map(lambda j: build(*j), [(i + k, g, b) for k, (g, b) in enumerate(good)]):
                count['built'] += bool(r['loads']); log.write(json.dumps(r) + '\n'); got.append(r)
            i += len(good)
    print(dict(count)); over = lambda r: sum(max(0, l - 14) for l in r['loads'])
    for r in sorted((r for r in got if r['loads']), key=lambda r: over(r))[:12]: print(over(r), r['name'], r['loads'], 'riders', r['riders'], 'blocks', round(sum(r['loads']) / len(r['loads']) - sum(r['riders']) / len(r['riders']), 1))
    table_ = collections.defaultdict(list)
    for r in got: table_[len(r['words']), max(r['riders'])].append(r)
    for k, rs in sorted(table_.items()):
        ls = sorted(max(r['loads']) for r in rs if r['loads']); print('segments, most riders', k, len(rs), 'graphs', len(ls), 'built', 'best', ls[:1], 'middle', ls[len(ls) // 2] if ls else '')
