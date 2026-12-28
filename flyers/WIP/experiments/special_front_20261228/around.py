"""Every graph that differs from that of a flyer in the mover of one move (or of one move each of two heavy segments, picked at random), going on from its blocks: around.py EXE FLYER OUT MINUTES JOBS STEPS. Only moves of the heaviest segments, or that these make. OUT/log.jsonl; the same command again goes on, and begins from the lightest one so far."""
import itertools, json, os, random, sys, threading, time
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), *4 * ['..']); sys.path.append(os.path.join(ROOT, 'tools'))
import breed, graphs, next_step
exe, flyer, out, minutes, jobs, steps = os.path.abspath(sys.argv[1]), sys.argv[2], sys.argv[3], float(sys.argv[4]), int(sys.argv[5]), int(sys.argv[6])
os.makedirs(out, exist_ok=True); space, lock, log = graphs.Space(exe, 4, 12), threading.Lock(), f'{out}/log.jsonl'
graph, loads = graphs.look(exe, flyer); best = next_step.level(loads), flyer, graph, loads
seen, rng, end = {breed.name_of(graph)}, random.Random(time.time()), time.time() + 60 * minutes
for r in graphs.rows_of(log):
    seen.add(r['graph'])
    if r['loads'] and next_step.level(r['loads']) < best[0]: best = next_step.level(r['loads']), f"{out}/{r['flyer']}", graphs.parse(r['text']), r['loads']
def changes(graph, loads):
    words, made = space.inner(graph); heavy = {v for v, l in enumerate(loads) if l == max(loads)}
    one = [((v, t), (kind, s)) for (v, t), old in made.items() if v in heavy or old[1] in heavy for kind in ('push', 'pull') for s in range(len(words)) if s != v and (kind, s) != old and t in space.by[kind][words[s], words[v]]]
    two = [rng.sample(one, 2) for _ in range(3000)]
    for new in [[x] for x in rng.sample(one, len(one))] + two:
        g = space.graph((words, {**made, **dict(new)}))
        if breed.name_of(g) not in seen and graphs.whole(g): yield g
def work(k):
    global best
    while time.time() < end:
        with lock:
            now = best; found = list(itertools.islice(changes(now[2], now[3]), 25))
        known = [(e['burden'], g) for g in found if (e := graphs.estimate(exe, g))]
        if not known: return
        graph = min(known, key=lambda x: x[0])[1]; name = breed.name_of(graph)
        with lock:
            if name in seen: continue
            seen.add(name)
        loads = graphs.build(exe, graph, steps, rng.randrange(10**6), f'{out}/{name}', builders=1, old=now[1])
        with lock:
            open(log, 'a').write(json.dumps(dict(name='change', graph=name, text=graphs.text(graph), steps=steps, loads=loads, size=len(graph[0]), moves=4, cycle=12, above=now[0], flyer=name + '.flyer')) + '\n')
            if loads and next_step.level(loads) < best[0]: best = next_step.level(loads), f'{out}/{name}.flyer', graph, loads; print(f'{best[0]:.2f}', sorted(loads, reverse=True), name, flush=True)
threads = [threading.Thread(target=work, args=(k,)) for k in range(jobs)]
for t in threads: t.start()
for t in threads: t.join()
print(len(seen), 'graphs, lightest', best[0], best[1])
