"""The best regular middle (last move pulled, the others pushed by the same neighbour, k - m) with every back: backs.py MOVES SEGMENTS STEPS SEEDS SHOW [TRIES [FIRST_SEED]]
The first m segments have nobody behind them. Each of their moves can be pulled by segment k + i + 1, or pushed by segment k + 2, which begins at the right tick too and is a bit in front (it has to reach back). A digit per move: p pulled, h pushed. The front m segments are only pushed.
Results: out/backs.jsonl"""
import itertools, random; from strands import *
def graph(m, n, back):
    c = 2 * m + 4; arrows = collections.Counter()
    for k in range(n):
        for i in range(m):
            if k < m: a = (k, 'pull', k + i + 1) if back[k][i] == 'p' else (k, 'push', k + 2)
            else: a = (k, 'pull', k + m) if i == m - 1 and k + m < n else (k, 'push', k - m)
            arrows[a] += 1
    group = list(range(n)); find = lambda a: a if group[a] == a else find(group[a])
    for v, _, s in arrows: group[find(v)] = find(s)
    if len({find(k) for k in range(n)}) > 1: return None
    return '\n'.join(['word ' + ''.join('1' if (t - 2 * k) % c in range(0, 2 * m, 2) else '0' for t in range(c)) for k in range(n)] + [f'arrow {v} {w} {s} {x}' for (v, w, s), x in arrows.items()]) + '\n'
if __name__ == '__main__':
    m, n, steps, seeds, show = map(int, sys.argv[1:6]); ways = [''.join(w) for w in itertools.product('ph', repeat=m)]; every = list(itertools.product(ways, repeat=m))
    if len(sys.argv) > 6: every = random.Random(1).sample(every, min(len(every), int(sys.argv[6])))
    first = int(sys.argv[7]) if len(sys.argv) > 7 else 1; jobs = [(b, t, s) for b in every if (t := graph(m, n, b)) for s in range(first, first + seeds)]
    if os.environ.get('ONLY'): jobs = [j for j in jobs if '_'.join(j[0]) in os.environ['ONLY'].split(',')]
    def one(j): b, t, s = j; name = f'{HERE}/out/back_{m}_{n}_{"_".join(b)}'; open(name + '.t', 'w').write(t); return dict(name=os.path.basename(name), back='_'.join(b), moves=m, n=n, text=t, gives=gives(t), steps=steps, seed=s, loads=build(name, steps, s))
    with ThreadPoolExecutor(int(os.environ.get('THREADS', 14))) as pool: got = list(pool.map(one, jobs))
    open(HERE + '/out/backs.jsonl', 'a').writelines(json.dumps(r) + '\n' for r in got); by = collections.defaultdict(list); [by[r['back']].append(r['loads'] or [99]) for r in got]; print(f'N{m}, {n} segments, {len(by)} backs, PLs', sorted(collections.Counter(max(r['loads'] or [99]) for r in got).items()))
    for b, ls in sorted(by.items(), key=lambda x: (sum(map(max, x[1])), sum(l.count(max(l)) for l in x[1])))[:show]: l = min(ls, key=lambda l: (max(l), l.count(max(l)))); print(' ', b, 'PLs', sorted(map(max, ls)), l, flush=True)
