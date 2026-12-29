"""Longer and longer builds of the best graphs of all logs here: deep.py OUT SPEED SKIP GRAPHS:TIMES:SEEDS.. A round builds the best GRAPHS so far with TIMES times 12,000 steps, SEEDS times each; a graph is as good as its best build of the last round. SKIP: how many different graphs with the same number of segments may go in the first round. ROOTS=1: no graphs with three segments that push each other in a ring. FROM: other logs than all in out/."""
import collections, glob, json, os, sys, time
from concurrent.futures import ThreadPoolExecutor
import forward, graphs, next_step
out, speed, most, rounds = sys.argv[1], sys.argv[2], int(sys.argv[3]), [tuple(map(int, r.split(':'))) for r in sys.argv[4:]]; m, c = map(int, speed.split('/')); S = graphs.Space(forward.EXE, m, c); known = {}
for f in glob.glob(os.environ.get('FROM', 'out/*.jsonl')):
    for r in map(json.loads, open(f)):
        if not isinstance(r, dict) or not r.get('level') or 'a' not in r or len(r['words'][0]) != c or r['words'][0].count('1') != m: continue
        G = r['words'], {(v, k, s): n for v, k, s, n in r['a']}; i = S.inner(G); G = S.graph(i); k = graphs.text(G)
        if 'ROOTS' in os.environ and any(p == 'push' and all((a, 'push', b) in G[1] for a, b in ((s, t), (t, v))) for v, p, s in G[1] for t in range(len(G[0]))): continue
        if k not in known or r['level'] < known[k][0]: known[k] = r['level'], G, os.path.basename(f) + ' ' + str(r.get('back'))
order, seen = [], collections.Counter()
for x in sorted(known.values(), key=lambda x: x[0]):
    seen[len(x[1][0])] += 1
    if seen[len(x[1][0])] <= most: order.append(x)
os.makedirs(out + '.d', exist_ok=True); n = 0
for many, times, seeds in rounds:
    order = order[:many]; t0 = time.time(); jobs = [(j, s) for j in range(len(order)) for s in range(seeds)]
    def go(js):
        j, s = js; _, G, name = order[j]; path = f'{out}.d/{times}_{j}_{s}'; l = graphs.build(forward.EXE, G, 12000 * times, 1000 * times + 10 * j + s, path, 1); y = next_step.level(l) if l else 99
        with open(out + '.jsonl', 'a') as f: f.write(json.dumps(dict(words=G[0], a=[[v, k, q, w] for (v, k, q), w in sorted(G[1].items())], loads=l, steps=12000 * times * len(G[0]) // 10, how=f'deep {times}', level=y if l else None, back=name, flyer=path + '.flyer')) + '\n')
        return y
    with ThreadPoolExecutor(14) as p: ys = list(p.map(go, jobs))
    order = sorted([(min(y for y, js in zip(ys, jobs) if js[0] == j), x[1], x[2]) for j, x in enumerate(order)], key=lambda x: x[0]); print(f'{times} times, {time.time() - t0:.0f} s:', [(round(y, 2), len(G[0]), n) for y, G, n in order[:12]], flush=True)
