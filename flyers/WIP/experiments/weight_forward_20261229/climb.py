"""How light can a graph get for the estimate alone? climb.py OUT SPEED SECONDS START.. (files .flyer or lines of a log as LOG:BACK). 13 climbers change a graph like breed.py does and keep what has less `burden` (or up to a little more, less and less); then the least ones are built with 12,000 and the best with 96,000 steps."""
import json, math, random, sys, time
from concurrent.futures import ThreadPoolExecutor
import forward, graphs, next_step
out, speed, seconds, starts = sys.argv[1], sys.argv[2], float(sys.argv[3]), sys.argv[4:]; S = graphs.Space(forward.EXE, *map(int, speed.split('/'))); begin = []
for f in starts:
    if f.endswith('.flyer'): begin.append(S.inner(graphs.look(forward.EXE, f)[0]))
    else: log, back = f.split(':'); r = min((r for r in map(json.loads, open(log)) if back in r['back'] and r['level']), key=lambda r: r['level']); begin.append(S.inner((r['words'], {(v, k, s): c for v, k, s, c in r['a']})))
def go(i):
    rng = random.Random(i); now = begin[i % len(begin)]; ask = lambda g: graphs.estimate(forward.EXE, S.graph(g)); e = ask(now); y = e['burden']; load = [int(x) for x in e['loads']]; best = (y, now); t0 = time.time(); n = 0
    while (gone := (time.time() - t0) / seconds) < 1:
        c = S.child(now, rng, load)
        if not c or not graphs.whole(S.graph(c)): continue
        e = ask(c); n += 1
        if e and (e['burden'] <= y or rng.random() < math.exp((y - e['burden']) / (.3 * (1 - gone) + .01))):
            now, y, load = c, e['burden'], [int(x) for x in e['loads']]
            if y < best[0]: best = (y, now)
    return *best, n
with ThreadPoolExecutor(13) as p: ends = sorted(p.map(go, range(13)), key=lambda x: x[0])
print(speed, 'begin', [round(graphs.estimate(forward.EXE, S.graph(g))['burden'], 2) for g in begin], 'ends', [round(b, 2) for b, _, _ in ends], 'segments', [len(g[0]) for _, g, _ in ends], 'asked', sum(n for *_, n in ends), flush=True)
run = forward.Run(S, out, 0, 12000)
with ThreadPoolExecutor(13) as p: got = sorted((r for r in p.map(lambda x: run.build(x[1], f'climbed {x[0]:.2f}', None, None, 'climb'), ends) if r[0]), key=lambda r: r[0])
run.size = 96000
with ThreadPoolExecutor(8) as p: best = sorted((r for r in p.map(lambda r: run.build(r[2], 'climbed again', None, r[0], 'climb', 2), got[:8]) if r[0]), key=lambda r: r[0])
print('12,000:', [round(r[0], 2) for r in got], '96,000:', [round(r[0], 2) for r in best], best[0][1], best[0][3], flush=True)
