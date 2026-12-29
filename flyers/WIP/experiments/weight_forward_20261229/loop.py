"""Search with an estimate that learns from its own mistakes: loop.py OUT SPEED MINUTES START.. (.flyer files or LOG:BACK). Every round 13 climbers change graphs for the relearned score alone (relearn.py), from the best graphs so far; what they end at is built, and the score is fitted again with that, so holes in it close. The best graphs are built again with 8 and 64 times the steps when they are among the best."""
import json, math, os, random, sys, time
from concurrent.futures import ThreadPoolExecutor
import numpy as np
import forward, graphs, next_step, relearn
out, speed, minutes, starts = sys.argv[1], sys.argv[2], float(sys.argv[3]), sys.argv[4:]; S = graphs.Space(forward.EXE, *map(int, speed.split('/'))); V = round(10 * S.m / S.cycle, 2); CLIMB = float(os.environ.get('CLIMB', 45)); end = time.time() + 60 * minutes
old = [r for r in relearn.rows(['out/lesson.jsonl', '../tight_backs_20261229/out/asked.jsonl']) if r[4] == V]; from collections import Counter; many = Counter(r[5] for r in old); old = [r for r in old if many[r[5]] >= 20]; print(len(old), 'lessons', flush=True)
class Score:
    """The same as relearn.say for one graph, without numpy overhead that matters."""
    def __init__(self, p): self.p = p
    def __call__(self, G, e):
        r = quick(G, e); return float(relearn.say(self.p, (r[0], r[1], np.zeros(len(r[0]), int), np.array([r[2]]), np.zeros(1), None))[0])
def quick(G, e):
    n = len(G[0]); near, by = [set() for _ in range(n)], [set() for _ in range(n)]; got, made, push, seg = np.zeros(n), np.zeros(n), np.zeros(n), np.zeros(n)
    for ((v, k, s), c), q in zip(sorted(G[1].items()), e['strain']):
        near[v].add(s); near[s].add(v); seg[v] += q; seg[s] += q
        if k == 'pull': got[v] += c; made[s] += c
        else: by[v].add(s); push[s] += c
    P, B = np.array([len(x) for x in near]), np.array([len(x) for x in by]); m = lambda a, k: np.maximum(0, a - k)
    return np.array(e['loads'], float), np.stack([m(P, 2), m(P, 3), m(got, 1), m(got, 2), m(made, 1), m(push, 3), m(B, 1), np.sqrt(seg)], 1), float((seg ** 2).sum() ** .25)
begin = []
for f in starts:
    if f.endswith('.flyer'): begin.append(S.inner(graphs.look(forward.EXE, f)[0]))
    else: log, back = f.split(':'); r = min((r for r in map(json.loads, open(log)) if back in r['back'] and r['level']), key=lambda r: r['level']); begin.append(S.inner((r['words'], {(v, k, s): c for v, k, s, c in r['a']})))
run = forward.Run(S, out, 0, 12000); pool = ThreadPoolExecutor(13); count = __import__('itertools').count(1); known = {}  # text: [inner, estimate, levels at 1x, best longer level]
def build(g, times, how):
    seed = next(count); G = S.graph(g); path = f'{out}.d/{abs(hash((graphs.text(G), seed, times)))}'; l = graphs.build(forward.EXE, G, 12000 * times, seed, path, 1); y = next_step.level(l) if l else None
    with run.lock: run.log.write(json.dumps(dict(words=G[0], a=[[v, k, s, c] for (v, k, s), c in sorted(G[1].items())], loads=l, steps=12000 * times * len(G[0]) // 10, how=how, level=y, back='loop', flyer=path + '.flyer', times=times)) + '\n'); run.log.flush()
    return y
def climb(j):
    i, start, seconds, score = j; rng = random.Random(time.time_ns() + i); ask = lambda g: graphs.estimate(forward.EXE, S.graph(g)); now, e = start, ask(start); y = score(S.graph(now), e); load = [int(x) for x in e['loads']]; best = (y, now, e); t0 = time.time(); n = 0
    while (gone := (time.time() - t0) / seconds) < 1:
        c = S.child(now, rng, load)
        if not c or not graphs.whole(S.graph(c)): continue
        G = S.graph(c); f = ask(c); n += 1
        if not f: continue
        z = score(G, f)
        if graphs.text(G) in known: z += .15  # it is known already
        if z <= y or rng.random() < math.exp((y - z) / (.2 * (1 - gone) + .005)):
            now, y, load = c, z, [int(x) for x in f['loads']]
            if y < best[0]: best = (y, now, f)
    return *best, n
def learn(p):
    mine = [quick(S.graph(g), e) + (float(np.mean(ys)), V, f'{V} loop') for g, e, ys, _ in known.values() if ys]
    return relearn.fit(relearn.pack(old + mine * 4), start=p)
def try_out(gs, how):
    ys = list(pool.map(lambda ge: build(ge[0], 1, how), gs))
    for (g, e), y in zip(gs, ys): k = graphs.text(S.graph(g)); known.setdefault(k, [g, e, [], 99])[2].append(y if y else 30.)
    return ys
p = relearn.fit(relearn.pack(old)); try_out([(g, graphs.estimate(forward.EXE, S.graph(g))) for g in begin for _ in range(2)], 'loop start'); r = 0; best = 99
while time.time() < end:
    r += 1; p = learn(p); score = Score(p); order = sorted(known.values(), key=lambda x: np.mean(x[2]) + .3 / len(x[2])); tops = order[:8]; rng = random.Random(r)
    ends = list(pool.map(climb, [(i, tops[i % len(tops)][0] if i < 9 else rng.choice(begin), CLIMB, score) for i in range(13)])); seen = {}; [seen.setdefault(graphs.text(S.graph(g)), (g, e)) for _, g, e, _ in ends]
    ys = try_out(list(seen.values()), f'loop {r}'); said = [round(y, 2) for y, *_ in ends]
    # The best ones again: first with the same steps, then longer.
    order = sorted(known.values(), key=lambda x: np.mean(x[2]) + .3 / len(x[2])); try_out([(x[0], x[1]) for x in order[:13] if len(x[2]) < 6], f'loop again {r}'); order = sorted(known.values(), key=lambda x: np.mean(x[2]) + .3 / len(x[2])); todo = [x for x in order[:6] if x[3] == 99]
    for x, y in zip(todo, pool.map(lambda x: build(x[0], 8, f'loop long {r}'), todo)): x[3] = y or 98
    top = min(known.values(), key=lambda x: x[3]); print(f'round {r}: {sum(n for *_, n in ends)} asked, score {min(said):.2f} to {max(said):.2f}, built {sorted(round(y, 2) for y in ys if y)[:6]}; best of all by the middle of builds {np.mean(order[0][2]):.2f} ({len(order[0][0][0])} segments), longest {top[3]:.2f}; pull {p[2]:.2f}', flush=True)
print('best graphs:'); [print(round(float(np.mean(x[2])), 2), len(x[2]), x[3], len(x[0][0]), 'segments') for x in sorted(known.values(), key=lambda x: x[3])[:10]]
