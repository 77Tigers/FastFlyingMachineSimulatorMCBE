"""All regular patterns: every segment chooses for each of its moves on its own between a pull (move i by segment k + i + 1) and a push (by segment k - m), and the choice repeats: mixes.py MOVES SEGMENTS PERIOD STEPS SEEDS SHOW [TRIES]
At the ends, where one of the two is missing, it takes the other. Names: the moves that are pulled, per segment of the period, 0 is the first move, - is none. F as in the counting law (NOTES.md), for all strands together. TRIES: only so many patterns by chance. Results: out/mixes.jsonl"""
import itertools, random; from strands import *
def sets(m): return [s for r in range(m + 1) for s in itertools.combinations(range(m), r)]
def pattern(m, n, unit):
    c = 2 * m + 4; arrows = collections.Counter()
    for k in range(n):
        for i in range(m):
            pull, push = k + i + 1 < n, k - m >= 0
            if not pull and not push: return None
            by = pull and (i in unit[k % len(unit)] or not push); arrows[(k, 'pull', k + i + 1) if by else (k, 'push', k - m)] += 1
    return '\n'.join(['word ' + ''.join('1' if (t - 2 * k) % c in range(0, 2 * m, 2) else '0' for t in range(c)) for k in range(n)] + [f'arrow {v} {w} {s} {x}' for (v, w, s), x in arrows.items()]) + '\n'
def flow(m, unit): return sum(sum(i + 1 for i in s) - m * (m - len(s)) for s in unit) / len(unit)
def called(unit): return '_'.join(''.join(map(str, s)) or '-' for s in unit)
if __name__ == '__main__':
    m, n, period, steps, seeds, show = map(int, sys.argv[1:7]); units = []
    for u in itertools.product(sets(m), repeat=period):
        if period > 1 and len(set(u)) == 1: continue
        units.append(u)  # the ends make it matter where the period begins
    if len(sys.argv) > 7: units = random.Random(1).sample(units, min(len(units), int(sys.argv[7])))
    jobs = [(u, t, s) for u in units if (t := pattern(m, n, u)) for s in range(1, seeds + 1)]
    def one(j): u, t, s = j; name = f'{HERE}/out/mix_{m}_{n}_{called(u)}'; open(name + '.t', 'w').write(t); return dict(name=os.path.basename(name), unit=called(u), flow=flow(m, u), moves=m, n=n, text=t, gives=gives(t), steps=steps, seed=s, loads=build(name, steps, s))
    with ThreadPoolExecutor(int(os.environ.get('THREADS', 12))) as pool: got = list(pool.map(one, jobs))
    open(HERE + '/out/mixes.jsonl', 'a').writelines(json.dumps(r) + '\n' for r in got); by = collections.defaultdict(list); [by[r['unit'], r['flow']].append(r['loads'] or [99]) for r in got]
    print(f'N{m}, {n} segments, period {period}: {len(units)} patterns')
    for (u, f), ls in sorted(by.items(), key=lambda x: (min(map(max, x[1])), sum(l.count(max(l)) for l in x[1])))[:show]: l = min(ls, key=lambda l: (max(l), l.count(max(l)))); print(f'  pulled {u:12} F {f:+.1f} PLs {sorted(map(max, ls))}', l, flush=True)
