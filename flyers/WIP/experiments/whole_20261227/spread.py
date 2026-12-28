"""strands.py, but every segment may choose for each of its moves on its own, and what has to be given too much is spread out: spread.py MOVES SEGMENTS GRAPHS STEPS SEED
Random choices are improved until no single change makes the gives more even (squares of what a segment gives above m). Then every graph is built once. Results: out/spread.jsonl"""
import random; from strands import *
def graph(m, n, rnd):
    free = [(k, i) for k in range(n) for i in range(m) if k - m >= 0 and k + i + 1 < n]; pulled = {(k, i): (k - m < 0 or (k + i + 1 < n and rnd.random() < .5)) for k in range(n) for i in range(m)}
    src = lambda k, i, p: k + i + 1 if p else k - m; out = [0] * n
    for (k, i), p in pulled.items():
        if not 0 <= src(k, i, p) < n: return None
        out[src(k, i, p)] += 1
    cost = lambda x: max(0, x - m) ** 2; better = True
    while better:
        better = False; rnd.shuffle(free)
        for k, i in free:
            a, b = src(k, i, pulled[k, i]), src(k, i, not pulled[k, i]); d = cost(out[a] - 1) + cost(out[b] + 1) - cost(out[a]) - cost(out[b])
            if d < 0 or (d == 0 and rnd.random() < .1): out[a] -= 1; out[b] += 1; pulled[k, i] = not pulled[k, i]; better = better or d < 0
    arrows = collections.Counter((k, 'pull' if p else 'push', src(k, i, p)) for (k, i), p in pulled.items()); c = 2 * m + 4
    return '\n'.join(['word ' + ''.join('1' if (t - 2 * k) % c in range(0, 2 * m, 2) else '0' for t in range(c)) for k in range(n)] + [f'arrow {v} {w} {s} {x}' for (v, w, s), x in sorted(arrows.items())]) + '\n'
if __name__ == '__main__':
    m, n, count, steps, seed = map(int, sys.argv[1:6]); rnd = random.Random(seed); seen = []
    for _ in range(50 * count):
        t = graph(m, n, rnd)
        if t and t not in seen: seen.append(t)
        if len(seen) == count: break
    def one(j): i, t = j; name = f'{HERE}/out/spread_{m}_{n}_{seed}_{i}'; open(name + '.t', 'w').write(t); return dict(name=name, moves=m, n=n, text=t, gives=gives(t), steps=steps, loads=build(name, steps, 1))
    with ThreadPoolExecutor(int(os.environ.get('THREADS', 8))) as pool: got = list(pool.map(one, enumerate(seen)))
    open(HERE + '/out/spread.jsonl', 'a').writelines(json.dumps(r) + '\n' for r in got); ok = [r for r in got if r['loads']]; print(m, n, len(seen), 'graphs', len(ok), 'built, PLs', sorted(collections.Counter(max(r['loads']) for r in ok).items()), flush=True)
    for r in sorted(ok, key=lambda r: (max(r['loads']), r['loads'].count(max(r['loads']))))[:2]: print('  ', os.path.basename(r['name']), 'gives', *r['gives'], 'PL', max(r['loads']), r['loads'], flush=True)
