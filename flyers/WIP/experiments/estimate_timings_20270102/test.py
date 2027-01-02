"""Builds given graphs with the same effort: test.py EXE OUT STEPS SEEDS JOBS FILE..   FILE: .t, .flyer or .jsonl with `text`. OUT/log.jsonl, and a table with the lightest and the middle level per graph."""
import collections, json, os, sys, time, statistics as st
from concurrent.futures import ThreadPoolExecutor
sys.path.append('../../../../tools'); import graphs, next_step, breed
exe, out, steps, seeds, jobs = os.path.abspath(sys.argv[1]), sys.argv[2], int(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5]); os.makedirs(out + '/flyers', exist_ok=True); G = {}
for f in sys.argv[6:]:
    for t in ([r['text'] for r in graphs.rows_of(f)] if f.endswith('.jsonl') else [open(f).read() if f.endswith('.t') else graphs.text(graphs.look(exe, f)[0])]): G.setdefault(breed.name_of(graphs.parse(t)), (graphs.parse(t), os.path.basename(f)))
E = {n: graphs.estimate(exe, g)['expected'] for n, (g, _) in G.items()}; done = collections.defaultdict(list)
log = open(out + '/log.jsonl', 'a')
def one(job):
    seed, n = job; g = G[n][0]; path = f'{out}/flyers/{n}_{steps}_{seed}'; t = time.time(); loads = graphs.build(exe, g, steps, seed, path, builders=1)
    log.write(json.dumps(dict(name='test', moves=g[0][0].count('1'), cycle=len(g[0][0]), size=len(g[0]), seed=seed, steps=steps, loads=loads, seconds=round(time.time() - t, 1), graph=n, expected=E[n], text=graphs.text(g), flyer=os.path.basename(path) + '.flyer' if loads else None)) + '\n'); log.flush()
    if loads: done[n].append(float(next_step.level(loads)))
with ThreadPoolExecutor(jobs) as p: list(p.map(one, [(s, n) for s in range(1, seeds + 1) for n in G]))
for n in sorted(G, key=lambda n: E[n]): print(n, G[n][1][:28].ljust(28), len(G[n][0][0]), f'expected {E[n]:.2f}', f'best {min(done[n]):.2f} middle {st.median(done[n]):.2f}' if done[n] else 'nothing', flush=True)
if len(done) > 5: a = [(E[n], st.median(v), min(v)) for n, v in done.items()]; print('link with the middle', round(st.correlation([x[0] for x in a], [x[1] for x in a]), 2), 'with the best', round(st.correlation([x[0] for x in a], [x[2] for x in a]), 2))
